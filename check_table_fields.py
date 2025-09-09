#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
检查飞书多维表格的字段结构
Check Feishu bitable field structure
"""

import asyncio
import sys
import os

# Add project root to path
sys.path.append(os.path.dirname(os.path.abspath(__file__)))

import config

try:
    import lark_oapi as lark
    from lark_oapi.api.bitable.v1 import *
except ImportError as e:
    print(f"❌ Import error: {e}")
    sys.exit(1)

async def get_table_fields():
    """获取表格字段信息"""
    print("📋 Getting table field structure...")
    
    client = lark.Client.builder() \
        .app_id(config.FEISHU_APP_ID) \
        .app_secret(config.FEISHU_APP_SECRET) \
        .build()
    
    try:
        # 获取表格字段
        request = ListAppTableFieldRequest.builder() \
            .app_token(config.FEISHU_BITABLE_APP_TOKEN) \
            .table_id(config.FEISHU_CONTENT_TABLE_ID) \
            .build()
        
        loop = asyncio.get_event_loop()
        response = await loop.run_in_executor(None, client.bitable.v1.app_table_field.list, request)
        
        if response.success():
            fields = response.data.items if response.data else []
            print(f"✅ Found {len(fields) if fields else 0} fields:")
            if fields:
                for i, field in enumerate(fields):
                    print(f"   {i+1}. Field Name: '{field.field_name}', ID: {field.field_id}, Type: {field.type}")
            else:
                print("   No fields found in this table")
            return fields
        else:
            print(f"❌ Cannot get table fields: {response.code}: {response.msg}")
            return None
    except Exception as e:
        print(f"❌ Exception getting table fields: {e}")
        return None

def main():
    """主函数"""
    print("=" * 70)
    print("🔍 Feishu Table Field Structure Check")
    print("🔍 飞书表格字段结构检查")
    print("=" * 70)
    
    result = asyncio.run(get_table_fields())
    
    if result:
        print(f"\n✅ Field check completed!")
        sys.exit(0)
    else:
        print(f"\n❌ Field check failed.")
        sys.exit(1)

if __name__ == "__main__":
    main()