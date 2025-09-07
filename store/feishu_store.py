# 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
# 1. 不得用于任何商业用途。
# 2. 使用时应遵守目标平台的使用条款和robots.txt规则。
# 3. 不得进行大规模爬取或对平台造成运营干扰。
# 4. 应合理控制请求频率，避免给目标平台带来不必要的负担。
# 5. 不得用于任何非法或不当的用途。
#
# 详细许可条款请参阅项目根目录下的LICENSE文件。
# 使用本代码即表示您同意遵守上述原则和LICENSE中的所有条款。

import asyncio
import json
from typing import Dict, List, Optional, Any
import time

import config
from base.base_crawler import AbstractStore
from tools import utils

try:
    import lark_oapi as lark
    from lark_oapi.api.bitable.v1 import (
        CreateAppTableRecordRequest, 
        BatchCreateAppTableRecordRequest,
        BatchCreateAppTableRecordRequestBody,
        UpdateAppTableRecordRequest
    )
    FEISHU_AVAILABLE = True
except ImportError as e:
    FEISHU_AVAILABLE = False
    print(f"Warning: lark-oapi import failed: {e}")
except Exception as e:
    FEISHU_AVAILABLE = False
    print(f"Warning: lark-oapi loading error: {e}")


def _mask(s: Optional[str], head: int = 3, tail: int = 4) -> str:
    try:
        if not s:
            return ""
        if len(s) <= head + tail:
            return "*" * len(s)
        return f"{s[:head]}***{s[-tail:]}"
    except Exception:
        return "***"


class FeishuBitableStoreImplement(AbstractStore):
    """
    飞书多维表格存储实现类
    """
    
    def __init__(self):
        print("🔧 [Feishu] Initializing Feishu storage...")
        
        if not FEISHU_AVAILABLE:
            raise ImportError("lark-oapi package is required for Feishu storage. Install it with: pip install lark-oapi")
        
        if not config.FEISHU_APP_ID or not config.FEISHU_APP_SECRET:
            raise ValueError("FEISHU_APP_ID and FEISHU_APP_SECRET must be configured in base_config.py")
        
        if not config.FEISHU_BITABLE_APP_TOKEN:
            raise ValueError("FEISHU_BITABLE_APP_TOKEN must be configured in base_config.py")
        
        print(f"🔧 [Feishu] App ID: {_mask(config.FEISHU_APP_ID)}")
        print(f"🔧 [Feishu] Bitable Token: {_mask(config.FEISHU_BITABLE_APP_TOKEN)}")
        print(f"🔧 [Feishu] Content Table: {_mask(config.FEISHU_CONTENT_TABLE_ID)}")
        
        # 初始化飞书客户端
        self.client = lark.Client.builder() \
            .app_id(config.FEISHU_APP_ID) \
            .app_secret(config.FEISHU_APP_SECRET) \
            .build()
        
        self.app_token = config.FEISHU_BITABLE_APP_TOKEN
        self.content_table_id = config.FEISHU_CONTENT_TABLE_ID
        self.comment_table_id = config.FEISHU_COMMENT_TABLE_ID
        self.creator_table_id = config.FEISHU_CREATOR_TABLE_ID
        
        self.enable_dedup = config.FEISHU_ENABLE_DEDUP
    
    async def _execute_request(self, request_func, *args, **kwargs):
        """
        执行飞书API请求，带有重试机制
        """
        max_retries = 3
        retry_delay = 1
        
        for attempt in range(max_retries):
            try:
                # 由于飞书SDK是同步的，我们需要在异步环境中执行
                loop = asyncio.get_event_loop()
                response = await loop.run_in_executor(None, request_func, *args, **kwargs)
                
                if response.success():
                    return response.data
                else:
                    print(f"Feishu API error: {response.code}: {response.msg}")
                    if attempt < max_retries - 1:
                        await asyncio.sleep(retry_delay * (attempt + 1))
                        continue
                    else:
                        raise Exception(f"Feishu API failed after {max_retries} retries: {response.code}: {response.msg}")
            
            except Exception as e:
                print(f"Feishu request error (attempt {attempt + 1}/{max_retries}): {str(e)}")
                if attempt < max_retries - 1:
                    await asyncio.sleep(retry_delay * (attempt + 1))
                else:
                    raise e
    
    async def _check_record_exists(self, table_id: str, unique_field: str, unique_value: str) -> Optional[str]:
        """
        检查记录是否已存在，返回record_id（如果存在）
        暂时禁用复杂的搜索功能，直接返回None以总是创建新记录
        """
        # 暂时禁用去重功能以确保基本功能能正常工作
        return None
    
    async def _create_record(self, table_id: str, fields: Dict[str, Any]) -> bool:
        """
        创建记录
        """
        try:
            request = BatchCreateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(table_id) \
                .request_body(
                    BatchCreateAppTableRecordRequestBody.builder()
                    .records([{"fields": fields}])
                    .build()
                ) \
                .build()
            
            await self._execute_request(self.client.bitable.v1.app_table_record.batch_create, request)
            return True
            
        except Exception as e:
            print(f"Error creating record: {str(e)}")
            return False
    
    async def _update_record(self, table_id: str, record_id: str, fields: Dict[str, Any]) -> bool:
        """
        更新记录
        """
        try:
            request = UpdateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(table_id) \
                .record_id(record_id) \
                .request_body(
                    UpdateAppTableRecordRequestBody.builder()
                    .fields(fields)
                    .build()
                ) \
                .build()
            
            await self._execute_request(self.client.bitable.v1.app_table_record.update, request)
            return True
            
        except Exception as e:
            print(f"Error updating record: {str(e)}")
            return False
    
    def _convert_to_feishu_fields(self, item: Dict, field_mapping: Dict[str, str]) -> Dict[str, Any]:
        """
        将数据项转换为飞书多维表格字段格式
        根据表格字段类型进行适当转换
        """
        fields = {}
        
        # 定义数值类型字段
        numeric_fields = {
            'id',
            'liked_count', 'collected_count', 'comment_count', 'share_count',
            'time', 'last_update_time', 'add_ts', 'last_modify_ts'
        }
        
        for local_field, feishu_field in field_mapping.items():
            value = item.get(local_field)
            if value is not None and value != "":
                if feishu_field in numeric_fields:
                    # 数值类型字段
                    try:
                        if isinstance(value, str):
                            # 尝试转换字符串为数值
                            if '.' in value:
                                fields[feishu_field] = float(value)
                            else:
                                fields[feishu_field] = int(value)
                        else:
                            fields[feishu_field] = value
                    except (ValueError, TypeError):
                        print(f"Warning: Cannot convert {value} to number for field {feishu_field}")
                        continue
                elif isinstance(value, (dict, list)):
                    # 复杂对象转为JSON字符串
                    fields[feishu_field] = json.dumps(value, ensure_ascii=False)
                elif isinstance(value, bool):
                    # 布尔类型转为文本
                    fields[feishu_field] = "是" if value else "否"
                else:
                    # 其他类型转为字符串
                    fields[feishu_field] = str(value)
        
        # 添加时间戳
        current_timestamp = int(time.time())  # 使用秒级时间戳
        fields["last_modify_ts"] = current_timestamp
        
        return fields
    
    async def store_content(self, content_item: Dict):
        """
        存储内容数据到飞书多维表格
        """
        print(f"🚀 [Feishu] Attempting to store content: {content_item.get('note_id', 'unknown')}")
        
        if not self.content_table_id:
            print("Warning: FEISHU_CONTENT_TABLE_ID not configured, skipping content storage")
            return
        
        # 在转换前补全新增字段
        # add_ts: 首次写入时间戳（秒）
        if not content_item.get("add_ts"):
            content_item["add_ts"] = int(time.time())
        # id: 若未提供则回填为 note_id，便于兼容表字段“id”
        if not content_item.get("id") and content_item.get("note_id"):
            content_item["id"] = content_item.get("note_id")
        
        # 定义字段映射（本地字段名 -> 飞书字段名）
        # 根据实际表格字段结构，使用英文字段名
        field_mapping = {
            "id": "id",
            "note_id": "note_id",
            "title": "title", 
            "desc": "desc",
            "type": "type",
            "video_url": "video_url",
            "time": "time",
            "user_id": "user_id",
            "nickname": "nickname",
            "avatar": "avatar",
            "liked_count": "liked_count",
            "collected_count": "collected_count",
            "comment_count": "comment_count",
            "share_count": "share_count",
            "image_list": "image_list",
            "tag_list": "tag_list",
            "last_update_time": "last_update_time",
            # 新增字段
            "ip_location": "ip_location",
            "note_url": "note_url",
            "source_keyword": "source_keyword",
            "xsec_token": "xsec_token",
            "add_ts": "add_ts",
        }
        
        # 转换字段
        feishu_fields = self._convert_to_feishu_fields(content_item, field_mapping)
        
        # 飞书「选项」字段适配：source_keyword
        # 将字符串包装为选项对象，兼容单/多选
        if "source_keyword" in field_mapping:
            val = content_item.get("source_keyword")
            if isinstance(val, str) and val.strip():
                # 简化为直接提交选项名称（部分场景SDK自动处理新增选项）
                feishu_fields["source_keyword"] = val.strip()

        content_id = content_item.get("note_id")
        if not content_id:
            print("Warning: content_item missing note_id, cannot store")
            return
        
        # 检查记录是否已存在
        existing_record_id = await self._check_record_exists(
            self.content_table_id, "note_id", content_id
        )
        
        if existing_record_id:
            # 更新现有记录
            success = await self._update_record(
                self.content_table_id, existing_record_id, feishu_fields
            )
            if success:
                print(f"Updated content record in Feishu: {content_id}")
        else:
            # 创建新记录
            success = await self._create_record(self.content_table_id, feishu_fields)
            if success:
                print(f"Created new content record in Feishu: {content_id}")
    
    async def store_comment(self, comment_item: Dict):
        """
        存储评论数据到飞书多维表格
        """
        if not self.comment_table_id:
            print("Warning: FEISHU_COMMENT_TABLE_ID not configured, skipping comment storage")
            return
        
        # 定义字段映射
        field_mapping = {
            "comment_id": "评论ID",
            "note_id": "内容ID",
            "content": "评论内容",
            "user_id": "用户ID", 
            "nickname": "用户昵称",
            "avatar": "用户头像",
            "create_time": "评论时间",
            "like_count": "点赞数",
            "sub_comment_count": "子评论数",
            "parent_comment_id": "父评论ID",
            "pictures": "图片列表"
        }
        
        # 转换字段
        feishu_fields = self._convert_to_feishu_fields(comment_item, field_mapping)
        
        comment_id = comment_item.get("comment_id")
        if not comment_id:
            print("Warning: comment_item missing comment_id, cannot store")
            return
        
        # 检查记录是否已存在
        existing_record_id = await self._check_record_exists(
            self.comment_table_id, "评论ID", comment_id
        )
        
        if existing_record_id:
            # 更新现有记录
            success = await self._update_record(
                self.comment_table_id, existing_record_id, feishu_fields
            )
            if success:
                print(f"Updated comment record in Feishu: {comment_id}")
        else:
            # 创建新记录
            success = await self._create_record(self.comment_table_id, feishu_fields)
            if success:
                print(f"Created new comment record in Feishu: {comment_id}")
    
    async def store_creator(self, creator_item: Dict):
        """
        存储创作者数据到飞书多维表格
        """
        if not self.creator_table_id:
            print("Warning: FEISHU_CREATOR_TABLE_ID not configured, skipping creator storage")
            return
        
        # 定义字段映射
        field_mapping = {
            "user_id": "用户ID",
            "nickname": "用户昵称",
            "avatar": "用户头像",
            "desc": "用户描述",
            "gender": "性别",
            "ip_location": "IP位置",
            "follows": "关注数",
            "fans": "粉丝数",
            "interaction": "互动数",
            "liked_count": "获赞数"
        }
        
        # 转换字段
        feishu_fields = self._convert_to_feishu_fields(creator_item, field_mapping)
        
        user_id = creator_item.get("user_id")
        if not user_id:
            print("Warning: creator_item missing user_id, cannot store")
            return
        
        # 检查记录是否已存在
        existing_record_id = await self._check_record_exists(
            self.creator_table_id, "用户ID", user_id
        )
        
        if existing_record_id:
            # 更新现有记录
            success = await self._update_record(
                self.creator_table_id, existing_record_id, feishu_fields
            )
            if success:
                print(f"Updated creator record in Feishu: {user_id}")
        else:
            # 创建新记录
            success = await self._create_record(self.creator_table_id, feishu_fields)
            if success:
                print(f"Created new creator record in Feishu: {user_id}")
