# Xiaohongshu Tampermonkey Script Implementation Plan

## Project Overview

Transform the existing Xiaohongshu crawler system into a Tampermonkey script that intercepts search API requests to collect Note data from search results, then uploads to Feishu multi-dimensional tables with image attachments. The script automatically captures data when users browse search results by hooking fetch API calls.

## Core Data Structure Analysis

Only collect Note data from search results:

### Note Data from Search Results
Based on `note-item-from-search.json` structure:
```javascript
{
  note_id: string,          // id field from search result
  title: string,            // Extract from note_card if available
  desc: string,             // Extract from note_card desc
  type: string,             // note_card.type
  user_id: string,          // note_card.user.user_id
  nickname: string,         // note_card.user.nickname
  avatar: string,           // note_card.user.avatar
  liked_count: number,      // note_card.interact_info.liked_count
  collected_count: number,  // note_card.interact_info.collected_count
  comment_count: number,    // note_card.interact_info.comment_count
  share_count: number,      // note_card.interact_info.shared_count
  image_list: Array,        // note_card.image_list (for attachment upload)
  cover_image: string,      // note_card.cover.url_default
  publish_time: string,     // note_card.corner_tag_info[0].text
  xsec_token: string,       // xsec_token from root level
  search_keyword: string    // Current search keyword context
}
```

## Core API Endpoint Analysis

Only intercept search API endpoint:

### Search API
- **Endpoint**: `/api/sns/web/v1/search/notes`
- **Method**: GET
- **Function**: Get search result note list
- **Key Parameters**: keyword, page, sort, search_id

## Technical Implementation Plan

### 1. Request Interception Mechanism

Only hook `fetch` API to intercept search endpoint:

```javascript
// Hook Fetch API
const originalFetch = window.fetch;
window.fetch = async function(...args) {
  const response = await originalFetch.apply(this, args);
  const url = args[0];
  
  // Check if URL matches search endpoint
  if (url.includes('/api/sns/web/v1/search/notes')) {
    // Process the intercepted response
    await handleInterceptedResponse(url, response.clone());
  }
  
  return response;
};
```

### 2. Data Extraction and Processing

```javascript
// Data extraction processor based on actual search API response
class XHSDataExtractor {
  extractSearchNotes(responseData) {
    const notes = [];
    
    if (responseData.data && responseData.data.items) {
      for (const item of responseData.data.items) {
        if (item.model_type === 'note' && item.note_card) {
          const noteData = this.formatSearchNoteData(item);
          notes.push(noteData);
        }
      }
    }
    
    return notes;
  }
  
  formatSearchNoteData(item) {
    const noteCard = item.note_card;
    const interactInfo = noteCard.interact_info;
    
    return {
      note_id: item.id,
      title: noteCard.title || '',
      desc: noteCard.desc || '',
      type: noteCard.type, // "normal" or "video"
      user_id: noteCard.user.user_id,
      nickname: noteCard.user.nickname,
      avatar: noteCard.user.avatar,
      liked_count: this.parseCount(interactInfo.liked_count),
      collected_count: this.parseCount(interactInfo.collected_count),
      comment_count: this.parseCount(interactInfo.comment_count),
      share_count: this.parseCount(interactInfo.shared_count),
      cover_image: noteCard.cover?.url_default || '',
      image_list: this.extractImageUrls(noteCard.image_list || []),
      publish_time: noteCard.corner_tag_info?.[0]?.text || '',
      xsec_token: item.xsec_token // Note: at root level, not in note_card
    };
  }
  
  parseCount(countStr) {
    // Convert string numbers like "903" to integers
    return parseInt(countStr) || 0;
  }
  
  extractImageUrls(imageList) {
    return imageList.map(image => {
      // Find WB_DFT (default quality) URL first, fallback to WB_PRV
      const defaultImg = image.info_list?.find(info => info.image_scene === 'WB_DFT');
      const previewImg = image.info_list?.find(info => info.image_scene === 'WB_PRV');
      
      return {
        url: defaultImg?.url || previewImg?.url || '',
        width: image.width,
        height: image.height
      };
    }).filter(img => img.url); // Remove empty URLs
  }
}
```

### 3. Feishu API Integration

Based on existing `FeishuBitableStoreImplement` logic:

```javascript
class FeishuUploader {
  constructor() {
    this.appId = CONFIG.FEISHU_APP_ID;
    this.appSecret = CONFIG.FEISHU_APP_SECRET;
    this.appToken = CONFIG.FEISHU_BITABLE_APP_TOKEN;
    this.noteTableId = CONFIG.FEISHU_NOTE_TABLE_ID;
    this.accessToken = null;
  }
  
  async getAccessToken() {
    if (!this.accessToken) {
      const response = await GM_xmlhttpRequest({
        method: 'POST',
        url: 'https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal',
        headers: { 'Content-Type': 'application/json' },
        data: JSON.stringify({
          app_id: this.appId,
          app_secret: this.appSecret
        })
      });
      const data = JSON.parse(response.responseText);
      this.accessToken = data.tenant_access_token;
    }
    return this.accessToken;
  }
  
  async uploadImages(imageList) {
    // Upload images as attachments to Feishu
    const attachmentIds = [];
    
    for (const image of imageList) {
      if (image.url) {
        try {
          const attachmentId = await this.uploadSingleImage(image.url);
          if (attachmentId) {
            attachmentIds.push(attachmentId);
          }
        } catch (error) {
          console.warn('Failed to upload image:', image.url, error);
        }
      }
    }
    
    return attachmentIds;
  }
  
  async uploadSingleImage(imageUrl) {
    // Download image and upload as Feishu attachment
    const imageBlob = await this.downloadImage(imageUrl);
    if (!imageBlob) return null;
    
    const token = await this.getAccessToken();
    const formData = new FormData();
    formData.append('file', imageBlob);
    formData.append('parent_type', 'bitable_image');
    formData.append('parent_node', this.appToken);
    
    const response = await fetch('https://open.feishu.cn/open-apis/drive/v1/files/upload_all', {
      method: 'POST',
      headers: {
        'Authorization': `Bearer ${token}`
      },
      body: formData
    });
    
    const result = await response.json();
    return result.data?.file_token;
  }
  
  async downloadImage(url) {
    try {
      const response = await fetch(url);
      return await response.blob();
    } catch (error) {
      console.error('Failed to download image:', url, error);
      return null;
    }
  }
  
  async uploadNote(data) {
    // Upload cover image and all images as attachments
    const coverAttachmentId = data.cover_image ? 
      await this.uploadSingleImage(data.cover_image) : null;
    const imageAttachmentIds = await this.uploadImages(data.image_list);
    
    // Prepare note data with attachment references
    const noteFields = this.prepareNoteFields(data, imageAttachmentIds, coverAttachmentId);
    
    // Ensure table has required fields
    await this.ensureTableFields();
    
    // Upload to Feishu table
    await this.createRecord(this.noteTableId, noteFields);
  }
  
  prepareNoteFields(data, imageAttachmentIds = [], coverAttachmentId = null) {
    const fields = {
      '笔记ID': data.note_id,
      '标题': data.title,
      '描述': data.desc,
      '类型': data.type,
      '用户ID': data.user_id,
      '用户昵称': data.nickname,
      '用户头像': data.avatar,
      '点赞数': data.liked_count,
      '收藏数': data.collected_count,
      '评论数': data.comment_count,
      '分享数': data.share_count,
      '发布时间': data.publish_time,
      '采集时间': new Date().toISOString()
    };
    
    // Add cover image as attachment
    if (coverAttachmentId) {
      fields['封面图片'] = [{ file_token: coverAttachmentId }];
    }
    
    // Add image attachments
    if (imageAttachmentIds.length > 0) {
      fields['图片附件'] = imageAttachmentIds.map(id => ({ file_token: id }));
    }
    
    return fields;
  }
  
  async ensureTableFields() {
    // Auto-create table fields if they don't exist
    const requiredFields = [
      { name: '笔记ID', type: 'text' },
      { name: '标题', type: 'text' },
      { name: '描述', type: 'text' },
      { name: '类型', type: 'single_select', options: ['normal', 'video'] },
      { name: '用户ID', type: 'text' },
      { name: '用户昵称', type: 'text' },
      { name: '用户头像', type: 'url' },
      { name: '点赞数', type: 'number' },
      { name: '收藏数', type: 'number' },
      { name: '评论数', type: 'number' },
      { name: '分享数', type: 'number' },
      { name: '发布时间', type: 'text' },
      { name: '封面图片', type: 'attachment' },
      { name: '图片附件', type: 'attachment' },
      { name: '采集时间', type: 'datetime' }
    ];
    
    // Get existing fields
    const existingFields = await this.getTableFields();
    const existingFieldNames = existingFields.map(f => f.field_name);
    
    // Create missing fields
    for (const field of requiredFields) {
      if (!existingFieldNames.includes(field.name)) {
        await this.createTableField(field);
        console.log(`✅ Created field: ${field.name}`);
      }
    }
  }
  
  async getTableFields() {
    const token = await this.getAccessToken();
    const response = await fetch(
      `https://open.feishu.cn/open-apis/bitable/v1/apps/${this.appToken}/tables/${this.noteTableId}/fields`,
      {
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        }
      }
    );
    
    const result = await response.json();
    return result.data?.items || [];
  }
  
  async createTableField(fieldConfig) {
    const token = await this.getAccessToken();
    
    const fieldBody = {
      field_name: fieldConfig.name,
      type: this.mapFieldType(fieldConfig.type)
    };
    
    // Add options for single_select fields
    if (fieldConfig.type === 'single_select' && fieldConfig.options) {
      fieldBody.property = {
        options: fieldConfig.options.map(option => ({ name: option }))
      };
    }
    
    const response = await fetch(
      `https://open.feishu.cn/open-apis/bitable/v1/apps/${this.appToken}/tables/${this.noteTableId}/fields`,
      {
        method: 'POST',
        headers: {
          'Authorization': `Bearer ${token}`,
          'Content-Type': 'application/json'
        },
        body: JSON.stringify(fieldBody)
      }
    );
    
    return await response.json();
  }
  
  mapFieldType(type) {
    const typeMap = {
      'text': 1,
      'number': 2,
      'single_select': 3,
      'datetime': 5,
      'attachment': 17,
      'url': 15
    };
    return typeMap[type] || 1;
  }
}
```

### 4. Response Handler

```javascript
// Handle intercepted API responses
async function handleInterceptedResponse(url, response) {
  const data = await response.json();
  
  if (url.includes('/api/sns/web/v1/search/notes')) {
    // Process search results
    const notes = dataExtractor.extractSearchNotes(data);
    
    // Upload each note with images
    for (const noteData of notes) {
      try {
        await feishuUploader.uploadNote(noteData);
        console.log(`✅ Uploaded note: ${noteData.note_id}`);
      } catch (error) {
        console.error(`❌ Failed to upload note ${noteData.note_id}:`, error);
      }
    }
    
    console.log(`📋 Processed ${notes.length} notes from search results`);
  }
}
```

## Script Architecture Design

### 1. Main Entry File (main.js)
```javascript
// ==UserScript==
// @name         Xiaohongshu Search Data Collector
// @namespace    http://tampermonkey.net/
// @version      1.0
// @description  Collect Xiaohongshu search results with image attachments to Feishu
// @author       4ier
// @match        https://www.xiaohongshu.com/*
// @grant        GM_xmlhttpRequest
// @grant        GM_getValue
// @grant        GM_setValue
// @connect      open.feishu.cn
// @connect      sns-webpic-qc.xhscdn.com
// ==/UserScript==

(function() {
    'use strict';
    
    // Configuration management
    const config = new ConfigManager();
    
    // Core component initialization
    const dataExtractor = new XHSDataExtractor();
    const feishuUploader = new FeishuUploader();
    
    // Hook fetch API
    setupFetchHook();
    
    console.log('🚀 XHS Search Data Collector loaded');
})();
```

### 2. Configuration Management Module (config.js)
```javascript
class ConfigManager {
  constructor() {
    this.feishu = {
      appId: GM_getValue('FEISHU_APP_ID', ''),
      appSecret: GM_getValue('FEISHU_APP_SECRET', ''),
      appToken: GM_getValue('FEISHU_BITABLE_APP_TOKEN', ''),
      noteTableId: GM_getValue('FEISHU_NOTE_TABLE_ID', '')
    };
    
    // Configuration validation
    this.validateConfig();
  }
  
  validateConfig() {
    const required = ['appId', 'appSecret', 'appToken', 'noteTableId'];
    const missing = required.filter(key => !this.feishu[key]);
    
    if (missing.length > 0) {
      console.warn(`⚠️ Missing Feishu configuration: ${missing.join(', ')}`);
      console.log('Please configure via Tampermonkey script settings');
    }
  }
  
  isConfigured() {
    return this.feishu.appId && this.feishu.appSecret && 
           this.feishu.appToken && this.feishu.noteTableId;
  }
}
```

### 3. Fetch Hook Setup
```javascript
function setupFetchHook() {
  const originalFetch = window.fetch;
  
  window.fetch = async function(...args) {
    const response = await originalFetch.apply(this, args);
    const url = args[0];
    
    // Only process search endpoint
    if (url.includes('/api/sns/web/v1/search/notes')) {
      try {
        console.log('🔍 Intercepted search request:', url);
        await handleInterceptedResponse(url, response.clone());
      } catch (error) {
        console.error('❌ Error processing search response:', error);
      }
    }
    
    return response;
  };
  
  console.log('🎣 Fetch hook installed for search API');
}
```

## Deployment and Configuration

### 1. Feishu Application Configuration
1. Create Feishu custom app to get App ID and App Secret
2. Create empty multi-dimensional table and get app_token
3. **No manual field creation needed** - Script will auto-create these fields:
   - 笔记ID (Text)
   - 标题 (Text) 
   - 描述 (Text)
   - 类型 (Single Select: normal/video)
   - 用户ID (Text)
   - 用户昵称 (Text)
   - 用户头像 (URL)
   - 点赞数/收藏数/评论数/分享数 (Number)
   - 发布时间 (Text)
   - 封面图片 (Attachment) - **Now as attachment**
   - 图片附件 (Attachment)
   - 采集时间 (DateTime)
4. Grant app permissions: drive:drive, bitable:bitable

### 2. Tampermonkey Script Installation
1. Install Tampermonkey browser extension
2. Create new user script and paste the code
3. Configure Feishu credentials via Tampermonkey Values tab:
   - FEISHU_APP_ID
   - FEISHU_APP_SECRET  
   - FEISHU_BITABLE_APP_TOKEN
   - FEISHU_NOTE_TABLE_ID
4. Enable script and visit Xiaohongshu

### 3. Usage Flow
1. Browse Xiaohongshu and perform searches
2. **First run**: Script auto-creates required table fields
3. Script automatically intercepts search API responses
4. Cover image and all note images are uploaded as attachments
5. Note data with attachments are uploaded to Feishu table
6. Monitor collection status in browser console

## Security and Compliance Considerations

1. **Rate Limiting**: Implement request frequency limits to avoid burdening the platform
2. **User Privacy**: Only collect public data, no personal privacy information
3. **Error Handling**: Comprehensive exception handling and logging
4. **Configuration Security**: Encrypted storage of sensitive configuration info
5. **Compliance Statement**: Clear notation for educational and research use only

## Expected Features

1. ✅ Automatic search result collection
2. ✅ Real-time Feishu sync with image attachments
3. ✅ Data deduplication mechanism 
4. ✅ Error handling and logging
5. ✅ Configuration validation

## Development Priorities

1. **P0**: Search API interception and data extraction
2. **P1**: Feishu API integration for notes
3. **P2**: Image download and attachment upload
4. **P3**: Error handling and configuration validation
5. **P4**: Performance optimization and rate limiting

## Key Benefits

- **Simplified Collection**: Only intercepts search results, no complex interaction detection
- **Rich Data**: Captures all note metadata from search API  
- **Visual Content**: Preserves images as Feishu attachments
- **Real-time**: Immediate upload as users browse search results
- **Maintenance-free**: No manual clicking or intervention required

This plan is based on the mature architecture of the existing crawler system, implementing a more lightweight and user-friendly data collection experience through Tampermonkey scripts.