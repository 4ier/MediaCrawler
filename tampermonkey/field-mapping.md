# Xiaohongshu Search API Field Mapping

Based on the actual search response structure from `note-item-from-search.json`, here's the complete field mapping for data extraction:

## Search Response Structure
```
{
  "api": "search",
  "id": "684690a30000000023016d03",
  "model_type": "note",
  "note_card": { ... },
  "xsec_token": "ABsCYBY-BzFJ2Mai4RWlB19K9vvtjUTR6aanjK87lp3iQ="
}
```

## Field Mapping Table

| Target Field | Source Path | Data Type | Example | Notes |
|--------------|-------------|-----------|---------|-------|
| **note_id** | `id` | string | `"684690a30000000023016d03"` | Primary identifier |
| **title** | `note_card.title` | string | `""` | May be empty for some notes |
| **desc** | `note_card.desc` | string | Extract from note content | Usually in description |
| **type** | `note_card.type` | string | `"normal"` | "normal" or "video" |
| **user_id** | `note_card.user.user_id` | string | `"625c287800000000100095c7"` | Author user ID |
| **nickname** | `note_card.user.nickname` | string | `"李Kk"` | Author nickname |
| **avatar** | `note_card.user.avatar` | string | `"https://sns-avatar-qc.xhscdn.com/..."` | Author avatar URL |
| **liked_count** | `note_card.interact_info.liked_count` | string→number | `"903"` | Convert to integer |
| **collected_count** | `note_card.interact_info.collected_count` | string→number | `"189"` | Convert to integer |
| **comment_count** | `note_card.interact_info.comment_count` | string→number | `"407"` | Convert to integer |
| **share_count** | `note_card.interact_info.shared_count` | string→number | `"333"` | Convert to integer |
| **cover_image** | `note_card.cover.url_default` | string | `"http://sns-webpic-qc.xhscdn.com/..."` | Cover image URL |
| **image_list** | `note_card.image_list` | Array | `[{info_list: [...]}]` | Array of image objects |
| **publish_time** | `note_card.corner_tag_info[0].text` | string | `"06-09"` | Publication date |
| **xsec_token** | `xsec_token` | string | `"ABsCYBY-BzFJ2..."` | Security token |

## Image List Structure

Each image in `note_card.image_list` has this structure:
```javascript
{
  "info_list": [
    {
      "url": "http://sns-webpic-qc.xhscdn.com/202509081720/d0e13a11191599aa025fb0642a2cc30e/notes_pre_post/1040g3k831igj9egnnse05ois51s415e7c4fftu0!nc_n_webp_mw_1",
      "image_scene": "WB_DFT"  // Default quality
    },
    {
      "url": "http://sns-webpic-qc.xhscdn.com/202509081720/b12ae367fe42df5e26e0e604becdab7b/notes_pre_post/1040g3k831igj9egnnse05ois51s415e7c4fftu0!nc_n_webp_prv_1", 
      "image_scene": "WB_PRV"  // Preview quality
    }
  ],
  "height": 1429,
  "width": 1170
}
```

**Image URL Priority**: Use `WB_DFT` (default quality) URLs for attachment upload.

## Data Extraction Implementation

```javascript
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
      type: noteCard.type,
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
      xsec_token: item.xsec_token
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

## Feishu Table Field Mapping

| Feishu Field | Source | Type |
|--------------|--------|------|
| 笔记ID | note_id | Text |
| 用户昵称 | nickname | Text |
| 用户ID | user_id | Text |
| 用户头像 | avatar | URL |
| 点赞数 | liked_count | Number |
| 收藏数 | collected_count | Number |
| 评论数 | comment_count | Number |
| 分享数 | share_count | Number |
| 类型 | type | Single Select |
| 发布时间 | publish_time | Text |
| 封面图片 | cover_image | URL |
| 图片附件 | image_list (processed) | Attachment |
| 安全令牌 | xsec_token | Text |
| 采集时间 | new Date() | DateTime |

## Notes

1. **Count Fields**: All interaction counts are returned as strings, need parseInt() conversion
2. **Image Priority**: Always prefer WB_DFT over WB_PRV for better quality
3. **Empty Fields**: Some notes may have empty title or desc fields
4. **Security Token**: xsec_token is at root level, not in note_card
5. **Time Format**: publish_time is in "MM-DD" format, not full timestamp