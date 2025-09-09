# 声明：本代码仅供学习和研究目的使用。使用者应遵守以下原则：
# 1. 不得用于任何商业用途。
# 2. 使用时应遵守目标平台的使用条款和robots.txt规则。
# 3. 不得进行大规模爬取或对平台造成运营干扰。
# 4. 应合理控制请求频率，避免给目标平台带来不必要的负担。
# 5. 不得用于任何非法或不当的用途。
#
# 详细许可条款请参阅项目根目录下的LICENSE文件。
# 使用本代码即表示您同意遵守上述原则和LICENSE中的所有条款。

# -*- coding: utf-8 -*-
# @Author  : 4ier
# @Time    : 2024/09/08
# @Desc    : 飞书多维表格存储实现类

import asyncio
import json
import time
from typing import Dict, Any, Optional, List
from datetime import datetime

try:
    import lark_oapi as lark
    from lark_oapi.api.bitable.v1 import *
    LARK_AVAILABLE = True
except ImportError:
    LARK_AVAILABLE = False

import config
from base.base_crawler import AbstractStore
from tools import utils


class FeishuBitableStoreImplement(AbstractStore):
    """飞书多维表格存储实现类"""
    
    def __init__(self):
        if not LARK_AVAILABLE:
            raise ImportError("lark-oapi is required for Feishu storage. Install it with: pip install lark-oapi")
        
        # 验证必需的配置
        if not all([config.FEISHU_APP_ID, config.FEISHU_APP_SECRET, config.FEISHU_BITABLE_APP_TOKEN]):
            raise ValueError("Feishu credentials not configured. Please set FEISHU_APP_ID, FEISHU_APP_SECRET, and FEISHU_BITABLE_APP_TOKEN")
        
        # 初始化飞书客户端
        self.client = lark.Client.builder() \
            .app_id(config.FEISHU_APP_ID) \
            .app_secret(config.FEISHU_APP_SECRET) \
            .log_level(lark.LogLevel.ERROR) \
            .build()
        
        # 配置参数
        self.app_token = config.FEISHU_BITABLE_APP_TOKEN
        self.content_table_id = getattr(config, 'FEISHU_CONTENT_TABLE_ID', '')
        self.comment_table_id = getattr(config, 'FEISHU_COMMENT_TABLE_ID', '')
        self.creator_table_id = getattr(config, 'FEISHU_CREATOR_TABLE_ID', '')
        self.request_timeout = getattr(config, 'FEISHU_REQUEST_TIMEOUT', 30)
        self.enable_dedup = getattr(config, 'FEISHU_ENABLE_DEDUP', True)
        
    def _prepare_content_fields(self, content_item: Dict) -> Dict[str, Any]:
        """准备内容数据的字段映射"""
        fields = {}
        
        # 基础字段映射
        field_mapping = {
            'id': 'ID',
            'note_id': '笔记ID',
            'title': '标题',
            'desc': '描述',
            'type': '类型',
            'video_url': '视频链接',
            'time': '发布时间',
            'user_id': '用户ID',
            'nickname': '用户昵称',
            'avatar': '用户头像',
            'liked_count': '点赞数',
            'collected_count': '收藏数',
            'comment_count': '评论数',
            'share_count': '分享数',
            'image_list': '图片列表',
            'tag_list': '标签列表',
            'last_update_time': '更新时间',
            'ip_location': 'IP属地',
            'note_url': '笔记链接',
            'source_keyword': '搜索关键词',
            'xsec_token': 'xsec_token'
        }
        
        for field_key, field_name in field_mapping.items():
            if field_key in content_item:
                value = content_item[field_key]
                
                # 特殊处理不同类型的字段
                if field_key in ['time', 'last_update_time']:
                    # 时间字段处理
                    if isinstance(value, (int, float)):
                        # Unix时间戳转换为日期时间字符串
                        fields[field_name] = datetime.fromtimestamp(value).strftime('%Y-%m-%d %H:%M:%S')
                    else:
                        fields[field_name] = str(value)
                elif field_key in ['image_list', 'tag_list']:
                    # 列表字段转换为字符串
                    if isinstance(value, list):
                        fields[field_name] = ', '.join(map(str, value))
                    else:
                        fields[field_name] = str(value)
                elif field_key in ['liked_count', 'collected_count', 'comment_count', 'share_count']:
                    # 数值字段
                    try:
                        fields[field_name] = int(value) if value is not None else 0
                    except (ValueError, TypeError):
                        fields[field_name] = 0
                else:
                    # 文本字段
                    fields[field_name] = str(value) if value is not None else ''
        
        return fields
    
    def _prepare_comment_fields(self, comment_item: Dict) -> Dict[str, Any]:
        """准备评论数据的字段映射"""
        fields = {}
        
        field_mapping = {
            'comment_id': '评论ID',
            'note_id': '笔记ID',
            'content': '评论内容',
            'user_id': '用户ID',
            'nickname': '用户昵称',
            'avatar': '用户头像',
            'create_time': '创建时间',
            'like_count': '点赞数',
            'sub_comment_count': '子评论数',
            'parent_comment_id': '父评论ID',
            'pictures': '图片列表'
        }
        
        for field_key, field_name in field_mapping.items():
            if field_key in comment_item:
                value = comment_item[field_key]
                
                if field_key in ['like_count', 'sub_comment_count']:
                    try:
                        fields[field_name] = int(value) if value is not None else 0
                    except (ValueError, TypeError):
                        fields[field_name] = 0
                elif field_key == 'pictures':
                    if isinstance(value, list):
                        fields[field_name] = ', '.join(map(str, value))
                    else:
                        fields[field_name] = str(value) if value else ''
                else:
                    fields[field_name] = str(value) if value is not None else ''
        
        return fields
    
    def _prepare_creator_fields(self, creator_item: Dict) -> Dict[str, Any]:
        """准备创作者数据的字段映射"""
        fields = {}
        
        field_mapping = {
            'user_id': '用户ID',
            'nickname': '用户昵称',
            'avatar': '用户头像',
            'desc': '用户简介',
            'gender': '性别',
            'ip_location': 'IP属地',
            'follows': '关注数',
            'fans': '粉丝数',
            'interaction': '互动数',
            'liked_count': '获赞数'
        }
        
        for field_key, field_name in field_mapping.items():
            if field_key in creator_item:
                value = creator_item[field_key]
                
                if field_key in ['follows', 'fans', 'interaction', 'liked_count']:
                    try:
                        fields[field_name] = int(value) if value is not None else 0
                    except (ValueError, TypeError):
                        fields[field_name] = 0
                else:
                    fields[field_name] = str(value) if value is not None else ''
        
        return fields
    
    async def _create_record(self, table_id: str, fields: Dict[str, Any]) -> bool:
        """创建记录到飞书多维表格"""
        if not table_id:
            print(f"Table ID not configured, skipping record creation")
            return False
        
        try:
            # 构建请求
            request = CreateAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(table_id) \
                .request_body(CreateAppTableRecordRequestBody.builder()
                             .fields(fields)
                             .build()) \
                .build()
            
            # 发送请求
            response = self.client.bitable.v1.app_table_record.create(request)
            
            # 检查响应
            if not response.success():
                print(f"Failed to create record: {response.code}, {response.msg}")
                return False
            
            print(f"✅ Record created successfully in table {table_id}")
            return True
            
        except Exception as e:
            print(f"❌ Error creating record: {e}")
            return False
    
    async def _check_record_exists(self, table_id: str, id_field: str, id_value: str) -> bool:
        """检查记录是否已存在（去重）"""
        if not self.enable_dedup or not table_id:
            return False
        
        try:
            # 构建查询请求
            request = ListAppTableRecordRequest.builder() \
                .app_token(self.app_token) \
                .table_id(table_id) \
                .filter(f'{id_field}="{id_value}"') \
                .page_size(1) \
                .build()
            
            # 发送请求
            response = self.client.bitable.v1.app_table_record.list(request)
            
            if response.success():
                items = response.data.items
                return len(items) > 0 if items else False
            
        except Exception as e:
            print(f"⚠️  Error checking record existence: {e}")
        
        return False
    
    async def store_content(self, content_item: Dict):
        """存储内容数据到飞书多维表格"""
        if not self.content_table_id:
            print("⚠️  Content table ID not configured, skipping content storage")
            return
        
        # 去重检查
        note_id = content_item.get('note_id', '')
        if note_id and await self._check_record_exists(self.content_table_id, '笔记ID', note_id):
            print(f"📋 Content {note_id} already exists, skipping...")
            return
        
        # 准备字段数据
        fields = self._prepare_content_fields(content_item)
        
        # 创建记录
        await self._create_record(self.content_table_id, fields)
    
    async def store_comment(self, comment_item: Dict):
        """存储评论数据到飞书多维表格"""
        if not self.comment_table_id:
            print("⚠️  Comment table ID not configured, skipping comment storage")
            return
        
        # 去重检查
        comment_id = comment_item.get('comment_id', '')
        if comment_id and await self._check_record_exists(self.comment_table_id, '评论ID', comment_id):
            print(f"💬 Comment {comment_id} already exists, skipping...")
            return
        
        # 准备字段数据
        fields = self._prepare_comment_fields(comment_item)
        
        # 创建记录
        await self._create_record(self.comment_table_id, fields)
    
    async def store_creator(self, creator_item: Dict):
        """存储创作者数据到飞书多维表格"""
        if not self.creator_table_id:
            print("⚠️  Creator table ID not configured, skipping creator storage")
            return
        
        # 去重检查
        user_id = creator_item.get('user_id', '')
        if user_id and await self._check_record_exists(self.creator_table_id, '用户ID', user_id):
            print(f"👤 Creator {user_id} already exists, skipping...")
            return
        
        # 准备字段数据
        fields = self._prepare_creator_fields(creator_item)
        
        # 创建记录
        await self._create_record(self.creator_table_id, fields)