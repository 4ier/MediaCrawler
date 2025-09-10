// ==UserScript==
// @name         Xiaohongshu Search Data Collector (Simple)
// @namespace    http://tampermonkey.net/
// @version      1.0
// @description  Collect Xiaohongshu search results to Feishu (URLs only)
// @author       4ier
// @match        https://www.xiaohongshu.com/*
// @grant        GM_xmlhttpRequest
// @connect      open.feishu.cn
// ==/UserScript==

(function () {
  "use strict";

  // Enhanced console logging
  const Logger = {
    prefix: "[XHS-Collector]",
    log: function (msg, ...args) {
      console.log(`${this.prefix} ${msg}`, ...args);
    },
    warn: function (msg, ...args) {
      console.warn(`${this.prefix} ⚠️ ${msg}`, ...args);
    },
    error: function (msg, ...args) {
      console.error(`${this.prefix} ❌ ${msg}`, ...args);
    },
    success: function (msg, ...args) {
      console.log(`${this.prefix} ✅ ${msg}`, ...args);
    },
    debug: function (msg, ...args) {
      console.debug(`${this.prefix} 🔍 ${msg}`, ...args);
    },
  };

  // Configuration management with dynamic Feishu settings from localStorage
  class ConfigManager {
    constructor() {
      // Base Feishu configuration
      this.feishu = {
        appId: "cli_a6176d1ea579900e",
        appSecret: "6TtPN8S9jiKpgELs5qEuQgXOViUfMWHa",
        appToken: "RS0cbTyYEauGuus4Pvrc2kYSnkc",
        noteTableId: "tblYbWalu2YHOdsv", // 小红书 for 李倩
        // noteTableId: 'tbl2hpSsHZIA5Q1k' // 油猴脚本测试
      };

      // Initialize from localStorage and setup monitoring
      this.updateFromLocalStorage();
      this.setupLocalStorageMonitoring();

      Logger.debug("Configuration loaded:", {
        appId: this.feishu.appId,
        appToken: this.feishu.appToken,
        noteTableId: this.feishu.noteTableId,
        hasSecret: !!this.feishu.appSecret,
      });
      this.validateConfig();
    }

    // Parse Feishu base URL to extract appToken and noteTableId
    parseFeishuUrl(baseUrl) {
      try {
        Logger.debug("Parsing Feishu URL:", baseUrl);
        
        // Extract appToken from URL path: /base/{appToken}
        const appTokenMatch = baseUrl.match(/\/base\/([^/?]+)/);
        const appToken = appTokenMatch ? appTokenMatch[1] : null;
        
        // Extract noteTableId from query parameter: ?table={noteTableId}
        const url = new URL(baseUrl);
        const noteTableId = url.searchParams.get('table');
        
        Logger.debug("Parsed URL components:", { appToken, noteTableId });
        
        return { appToken, noteTableId };
      } catch (error) {
        Logger.error("Failed to parse Feishu URL:", error);
        return { appToken: null, noteTableId: null };
      }
    }

    // Update configuration from localStorage
    updateFromLocalStorage() {
      try {
        const feishuBaseUrl = localStorage.getItem('feishu_base_url');
        if (feishuBaseUrl) {
          Logger.log("Found feishu_base_url in localStorage:", feishuBaseUrl);
          
          const { appToken, noteTableId } = this.parseFeishuUrl(feishuBaseUrl);
          
          if (appToken) {
            this.feishu.appToken = appToken;
            Logger.log("Updated appToken from localStorage:", appToken);
          }
          
          if (noteTableId) {
            this.feishu.noteTableId = noteTableId;
            Logger.log("Updated noteTableId from localStorage:", noteTableId);
          }
        } else {
          Logger.debug("No feishu_base_url found in localStorage, using defaults");
        }
      } catch (error) {
        Logger.error("Failed to update from localStorage:", error);
      }
    }

    // Setup localStorage monitoring for feishu_base_url changes
    setupLocalStorageMonitoring() {
      // Store original localStorage.setItem
      const originalSetItem = localStorage.setItem;
      const self = this;
      
      // Override localStorage.setItem to monitor changes
      localStorage.setItem = function(key, value) {
        const oldValue = localStorage.getItem(key);
        originalSetItem.call(this, key, value);
        
        // Check if feishu_base_url was changed
        if (key === 'feishu_base_url' && value !== oldValue) {
          Logger.log("Detected feishu_base_url change:", { oldValue, newValue: value });
          self.handleFeishuUrlChange(value);
        }
      };
      
      // Also monitor storage events (for changes from other tabs/windows)
      window.addEventListener('storage', (event) => {
        if (event.key === 'feishu_base_url' && event.newValue !== event.oldValue) {
          Logger.log("Detected feishu_base_url storage event:", { 
            oldValue: event.oldValue, 
            newValue: event.newValue 
          });
          self.handleFeishuUrlChange(event.newValue);
        }
      });
      
      Logger.success("localStorage monitoring setup completed");
    }

    // Handle feishu_base_url changes
    handleFeishuUrlChange(newUrl) {
      try {
        Logger.log("Processing feishu_base_url change:", newUrl);
        
        if (!newUrl) {
          Logger.warn("New feishu_base_url is empty, keeping current configuration");
          return;
        }
        
        const { appToken, noteTableId } = this.parseFeishuUrl(newUrl);
        
        let configChanged = false;
        
        if (appToken && appToken !== this.feishu.appToken) {
          this.feishu.appToken = appToken;
          Logger.success("Updated appToken:", appToken);
          configChanged = true;
        }
        
        if (noteTableId && noteTableId !== this.feishu.noteTableId) {
          this.feishu.noteTableId = noteTableId;
          Logger.success("Updated noteTableId:", noteTableId);
          configChanged = true;
        }
        
        if (configChanged) {
          // Notify other components that configuration changed
          this.validateConfig();
          
          // Update global feishuUploader instance if it exists
          if (window.feishuUploader) {
            window.feishuUploader.appToken = this.feishu.appToken;
            window.feishuUploader.noteTableId = this.feishu.noteTableId;
            // Clear cached access token to force refresh
            window.feishuUploader.accessToken = null;
            window.feishuUploader.tokenExpiresAt = null;
            Logger.success("Updated global feishuUploader configuration");
          }
          
          Logger.success("✅ Configuration updated successfully from localStorage");
        } else {
          Logger.debug("No configuration changes needed");
        }
        
      } catch (error) {
        Logger.error("Failed to handle feishu_base_url change:", error);
      }
    }

    validateConfig() {
      const required = ["appId", "appSecret", "appToken", "noteTableId"];
      const missing = required.filter((key) => !this.feishu[key]);

      if (missing.length > 0) {
        Logger.warn(`Missing Feishu configuration: ${missing.join(", ")}`);
        return false;
      }

      Logger.success("Configuration validation passed");
      return true;
    }

    isConfigured() {
      return (
        this.feishu.appId &&
        this.feishu.appSecret &&
        this.feishu.appToken &&
        this.feishu.noteTableId
      );
    }
  }

  // Data extraction processor
  class XHSDataExtractor {
    extractSearchNotes(responseData, keyword = "") {
      Logger.debug("Extracting notes from search response", responseData);
      const notes = [];

      try {
        if (!responseData.data || !responseData.data.items) {
          Logger.warn("No data.items found in response");
          return notes;
        }

        for (const item of responseData.data.items) {
          if (item.model_type === "note" && item.note_card) {
            try {
              const noteData = this.formatSearchNoteData(item, keyword);
              notes.push(noteData);
              Logger.debug(`Extracted note: ${noteData.note_id}`);
            } catch (error) {
              Logger.error(`Failed to extract note ${item.id}:`, error);
            }
          }
        }

        Logger.success(`Extracted ${notes.length} notes from search results`);
        return notes;
      } catch (error) {
        Logger.error("Failed to extract search notes:", error);
        return notes;
      }
    }

    formatSearchNoteData(item, keyword = "") {
      try {
        const noteCard = item.note_card;
        const interactInfo = noteCard.interact_info;

        const noteData = {
          note_id: item.id,
          title: noteCard.display_title || "",
          desc: noteCard.desc || "",
          type: noteCard.type,
          user_id: noteCard.user.user_id,
          nickname: noteCard.user.nickname,
          avatar: noteCard.user.avatar,
          liked_count: this.parseCount(interactInfo.liked_count),
          collected_count: this.parseCount(interactInfo.collected_count),
          comment_count: this.parseCount(interactInfo.comment_count),
          share_count: this.parseCount(interactInfo.shared_count),
          cover_image: noteCard.cover?.url_default || "",
          image_urls: this.extractImageUrls(noteCard.image_list || []),
          publish_time: noteCard.corner_tag_info?.[0]?.text || "",
          xsec_token: item.xsec_token,
          search_keyword: keyword,
        };

        Logger.debug(`Formatted note data for ${noteData.note_id}:`, noteData);
        return noteData;
      } catch (error) {
        Logger.error(`Failed to format note data for ${item.id}:`, error);
        throw error;
      }
    }

    parseCount(countStr) {
      try {
        return parseInt(countStr) || 0;
      } catch (error) {
        Logger.warn(`Failed to parse count: ${countStr}`, error);
        return 0;
      }
    }

    extractImageUrls(imageList) {
      try {
        Logger.debug(`Extracting URLs from ${imageList.length} images`);

        const urls = imageList
          .map((image, index) => {
            try {
              // Find WB_DFT (default quality) URL first, fallback to WB_PRV
              const defaultImg = image.info_list?.find(
                (info) => info.image_scene === "WB_DFT"
              );
              const previewImg = image.info_list?.find(
                (info) => info.image_scene === "WB_PRV"
              );

              return defaultImg?.url || previewImg?.url || "";
            } catch (error) {
              Logger.error(`Failed to extract URL for image ${index}:`, error);
              return "";
            }
          })
          .filter((url) => url); // Remove empty URLs

        Logger.debug(`Extracted ${urls.length} valid image URLs`);
        return urls.join(", "); // Join URLs as comma-separated string
      } catch (error) {
        Logger.error("Failed to extract image URLs:", error);
        return "";
      }
    }
  }

  // Simplified Feishu uploader (no image upload, no auto field creation)
  class FeishuUploader {
    constructor() {
      this.config = new ConfigManager();
      this.appId = this.config.feishu.appId;
      this.appSecret = this.config.feishu.appSecret;
      this.appToken = this.config.feishu.appToken;
      this.noteTableId = this.config.feishu.noteTableId;
      this.accessToken = null;
      this.tokenExpiresAt = null;

      Logger.debug("FeishuUploader initialized");
    }

    async getAccessToken() {
      // Check if token exists and is not expired (with 5 minute buffer)
      const now = Date.now();
      if (
        this.accessToken &&
        this.tokenExpiresAt &&
        now < this.tokenExpiresAt - 5 * 60 * 1000
      ) {
        Logger.debug("Using cached access token");
        return this.accessToken;
      }

      try {
        Logger.debug("Getting new Feishu access token");

        const response = await new Promise((resolve, reject) => {
          GM_xmlhttpRequest({
            method: "POST",
            url: "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal",
            headers: { "Content-Type": "application/json" },
            data: JSON.stringify({
              app_id: this.appId,
              app_secret: this.appSecret,
            }),
            onload: resolve,
            onerror: reject,
            ontimeout: reject,
          });
        });

        const data = JSON.parse(response.responseText);
        Logger.debug("Access token response:", data);

        if (data.code === 0) {
          this.accessToken = data.tenant_access_token;
          // Feishu tokens expire in 2 hours, set expiration time
          this.tokenExpiresAt = now + data.expire * 1000;
          Logger.success(
            `Access token obtained successfully, expires at ${new Date(
              this.tokenExpiresAt
            ).toISOString()}`
          );
        } else {
          throw new Error(`Failed to get access token: ${data.msg}`);
        }
      } catch (error) {
        Logger.error("Failed to get access token:", error);
        // Reset token info on error
        this.accessToken = null;
        this.tokenExpiresAt = null;
        throw error;
      }

      return this.accessToken;
    }

    prepareNoteFields(data) {
      try {
        Logger.debug("Preparing note fields", { noteId: data.note_id });

        const fields = {
          笔记ID: data.note_id, // 文本
          标题: data.title, // 文本
          描述: data.desc, // 文本
          类型: data.type, // 文本
          用户ID: data.user_id, // 文本
          用户昵称: data.nickname, // 文本
          用户头像: data.avatar, // 文本 (URL)
          点赞数: data.liked_count, // 数字
          收藏数: data.collected_count, // 数字
          评论数: data.comment_count, // 数字
          分享数: data.share_count, // 数字
          封面图片: data.cover_image, // 文本 (URL)
          图片链接: data.image_urls, // 文本 (逗号分隔的URLs)
          发布时间: data.publish_time, // 文本
          采集时间: new Date().toISOString(), // 文本 (ISO时间格式)
          xsec_token: data.xsec_token, // 文本
        };

        // Only add keyword field if it exists and has a value
        if (data.search_keyword && data.search_keyword.trim()) {
          fields["搜索关键词"] = data.search_keyword;
        }

        Logger.debug("Note fields prepared:", fields);
        return fields;
      } catch (error) {
        Logger.error("Failed to prepare note fields:", error);
        throw error;
      }
    }

    async findExistingRecords(noteIds) {
      try {
        Logger.debug(
          `Batch searching for existing records with ${noteIds.length} note IDs`
        );

        const token = await this.getAccessToken();

        // 使用 in 操作符一次性查找所有记录
        const filter = {
          conjunction: "or",
          conditions: noteIds.map((id) => ({
            field_name: "笔记ID",
            operator: "is",
            value: [id],
          })),
        };

        const url = `https://open.feishu.cn/open-apis/bitable/v1/apps/${this.appToken}/tables/${this.noteTableId}/records/search`;

        const requestBody = {
          filter: filter,
          page_size: 500, // 最大页面大小，一次获取更多记录
        };

        Logger.debug("Batch search records payload:", requestBody);

        const response = await new Promise((resolve, reject) => {
          GM_xmlhttpRequest({
            method: "POST",
            url: url,
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
            },
            data: JSON.stringify(requestBody),
            onload: resolve,
            onerror: reject,
            ontimeout: reject,
          });
        });

        const result = JSON.parse(response.responseText);
        Logger.debug("Batch search records response:", result);

        if (result.code === 0) {
          const records = result.data?.items || [];
          Logger.debug(`Found ${records.length} existing records`);

          // 创建 Map，键为笔记ID，值为记录对象
          const existingRecordsMap = new Map();
          for (const record of records) {
            const noteId = record.fields["笔记ID"][0].text;
            if (noteId) {
              existingRecordsMap.set(noteId, record);
            }
          }

          return existingRecordsMap;
        } else {
          Logger.warn(`Batch search failed: ${result.msg}`);
          return new Map();
        }
      } catch (error) {
        Logger.error("Failed to batch search for existing records:", error);
        return new Map();
      }
    }

    async batchCreateRecords(tableId, records) {
      try {
        Logger.debug(
          `Batch creating ${records.length} records in table ${tableId}`
        );

        const token = await this.getAccessToken();

        const requestBody = {
          records: records.map((fields) => ({ fields })),
        };

        Logger.debug("Batch create records payload:", requestBody);

        const response = await new Promise((resolve, reject) => {
          GM_xmlhttpRequest({
            method: "POST",
            url: `https://open.feishu.cn/open-apis/bitable/v1/apps/${this.appToken}/tables/${tableId}/records/batch_create`,
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
            },
            data: JSON.stringify(requestBody),
            onload: resolve,
            onerror: reject,
            ontimeout: reject,
          });
        });

        const result = JSON.parse(response.responseText);
        Logger.debug("Batch create records response:", result);

        if (result.code === 0) {
          const createdCount = result.data?.records?.length || 0;
          Logger.success(`Batch created ${createdCount} records successfully`);
          return result;
        } else {
          throw new Error(`Failed to batch create records: ${result.msg}`);
        }
      } catch (error) {
        Logger.error("Failed to batch create records:", error);
        throw error;
      }
    }

    async batchUpdateRecords(tableId, records) {
      try {
        Logger.debug(
          `Batch updating ${records.length} records in table ${tableId}`
        );

        const token = await this.getAccessToken();

        const requestBody = {
          records: records,
        };

        Logger.debug("Batch update records payload:", requestBody);

        const response = await new Promise((resolve, reject) => {
          GM_xmlhttpRequest({
            method: "POST",
            url: `https://open.feishu.cn/open-apis/bitable/v1/apps/${this.appToken}/tables/${tableId}/records/batch_update`,
            headers: {
              Authorization: `Bearer ${token}`,
              "Content-Type": "application/json",
            },
            data: JSON.stringify(requestBody),
            onload: resolve,
            onerror: reject,
            ontimeout: reject,
          });
        });

        const result = JSON.parse(response.responseText);
        Logger.debug("Batch update records response:", result);

        if (result.code === 0) {
          const updatedCount = result.data?.records?.length || 0;
          Logger.success(`Batch updated ${updatedCount} records successfully`);
          return result;
        } else {
          throw new Error(`Failed to batch update records: ${result.msg}`);
        }
      } catch (error) {
        Logger.error("Failed to batch update records:", error);
        throw error;
      }
    }

    async batchUploadNotes(notesData) {
      try {
        Logger.debug(`Starting batch upload for ${notesData.length} notes`);

        if (!this.config.isConfigured()) {
          Logger.error("Feishu not configured, skipping batch upload");
          return;
        }

        // Step 1: Batch check which records already exist
        const noteIds = notesData.map((note) => note.note_id);

        Logger.debug(
          `Batch checking for existing records among ${noteIds.length} notes`
        );

        const existingRecords = await this.findExistingRecords(noteIds);

        Logger.debug(`Found ${existingRecords.size} existing records`);

        // Step 2: Separate notes into create and update batches
        const notesToCreate = [];
        const notesToUpdate = [];

        for (const noteData of notesData) {
          const fields = this.prepareNoteFields(noteData);

          if (existingRecords.has(noteData.note_id)) {
            notesToUpdate.push({
              record_id: existingRecords.get(noteData.note_id).record_id,
              fields: fields,
            });
          } else {
            notesToCreate.push(fields);
          }
        }

        Logger.log(
          `Batch processing: ${notesToCreate.length} new records, ${notesToUpdate.length} updates`
        );

        // Step 3: Execute batch operations
        const results = [];

        if (notesToCreate.length > 0) {
          Logger.log(`Batch creating ${notesToCreate.length} new records...`);
          const createResult = await this.batchCreateRecords(
            this.noteTableId,
            notesToCreate
          );
          results.push({ operation: "create", result: createResult });
        }

        if (notesToUpdate.length > 0) {
          Logger.log(
            `Batch updating ${notesToUpdate.length} existing records...`
          );
          const updateResult = await this.batchUpdateRecords(
            this.noteTableId,
            notesToUpdate
          );
          results.push({ operation: "update", result: updateResult });
        }

        Logger.success(
          `✅ Batch upload completed: ${notesToCreate.length} created, ${notesToUpdate.length} updated`
        );
        return results;
      } catch (error) {
        Logger.error(`Failed to batch upload notes:`, error);
        throw error;
      }
    }
  }

  // Global instances
  let dataExtractor;
  let feishuUploader;

  // Handle intercepted XHR API responses
  async function handleInterceptedXHRResponse(url, data, keyword = "") {
    try {
      Logger.debug(`Processing intercepted XHR response from: ${url}`);
      Logger.debug("Response data:", data);

      if (url.includes("/api/sns/web/v1/search/notes")) {
        // Process search results
        const notes = dataExtractor.extractSearchNotes(data, keyword);

        if (notes.length === 0) {
          Logger.warn("No notes found in search results");
          return;
        }

        Logger.log(
          `Found ${notes.length} notes in search results for keyword: "${keyword}"`
        );

        // Use batch upload for efficiency
        try {
          await feishuUploader.batchUploadNotes(notes);
          Logger.success(
            `📋 Completed batch processing ${notes.length} notes from search results`
          );
        } catch (error) {
          Logger.error(`❌ Batch upload failed:`, error);
          Logger.warn(
            "Please check your Feishu configuration and network connection"
          );
        }
      }
    } catch (error) {
      Logger.error("Failed to handle intercepted XHR response:", error);
    }
  }

  // Setup XMLHttpRequest hook
  function setupXHRHook() {
    try {
      const originalOpen = XMLHttpRequest.prototype.open;
      const originalSend = XMLHttpRequest.prototype.send;

      XMLHttpRequest.prototype.open = function (method, url, ...args) {
        this._url = url;
        this._method = method;
        return originalOpen.call(this, method, url, ...args);
      };

      XMLHttpRequest.prototype.send = function (data) {
        const xhr = this;
        const url = this._url;

        // Only process search endpoint
        if (url && url.includes("/api/sns/web/v1/search/notes")) {
          Logger.log("🔍 Intercepted XHR search request:", url);

          // Capture and parse request payload to extract keyword
          let keyword = "";
          try {
            if (data) {
              const payload = JSON.parse(data);
              keyword = payload.keyword || "";
              Logger.debug("Extracted search keyword:", keyword);
            }
          } catch (error) {
            Logger.warn("Failed to parse request payload for keyword:", error);
          }

          const originalOnLoad = xhr.onload;
          const originalOnReadyStateChange = xhr.onreadystatechange;

          // Hook into the response
          const handleResponse = async function () {
            if (xhr.readyState === 4 && xhr.status === 200) {
              try {
                const responseData = JSON.parse(xhr.responseText);
                Logger.debug("XHR Response data:", responseData);
                await handleInterceptedXHRResponse(url, responseData, keyword);
              } catch (error) {
                Logger.error("❌ Error processing XHR search response:", error);
              }
            }
          };

          // Override both possible response handlers
          if (originalOnLoad) {
            xhr.onload = function (...args) {
              handleResponse();
              return originalOnLoad.apply(this, args);
            };
          }

          xhr.onreadystatechange = function (...args) {
            handleResponse();
            if (originalOnReadyStateChange) {
              return originalOnReadyStateChange.apply(this, args);
            }
          };
        }

        return originalSend.call(this, data);
      };

      Logger.success("🎣 XMLHttpRequest hook installed for search API");
    } catch (error) {
      Logger.error("Failed to setup XHR hook:", error);
    }
  }

  // Initialize components
  try {
    Logger.log("🚀 Initializing XHS Search Data Collector (Simple)...");

    // Configuration management
    const config = new ConfigManager();

    // Core component initialization
    dataExtractor = new XHSDataExtractor();
    feishuUploader = new FeishuUploader();
    
    // Expose feishuUploader globally for configuration updates
    window.feishuUploader = feishuUploader;

    // Hook XMLHttpRequest API
    setupXHRHook();

    Logger.success("🚀 XHS Search Data Collector loaded successfully");

    if (!config.isConfigured()) {
      Logger.warn(
        "Please configure Feishu credentials to start collecting data"
      );
    } else {
      Logger.success(
        "Ready to collect data - browse Xiaohongshu and search for content!"
      );
    }
  } catch (error) {
    Logger.error("Failed to initialize XHS Search Data Collector:", error);
  }
})();
