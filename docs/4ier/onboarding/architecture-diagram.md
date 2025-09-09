# MediaCrawler 架构图解

## 📊 系统整体架构

```
┌─────────────────────────────────────────────────────────────┐
│                    MediaCrawler 系统架构                      │
└─────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────┐
│                     Entry Layer (入口层)                      │
├─────────────────────────────────────────────────────────────┤
│  main.py          │  cmd_arg.py       │  config/             │
│  应用入口点         │  命令行参数解析     │  配置管理            │
└─────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────┐
│                   Factory Layer (工厂层)                      │
├─────────────────────────────────────────────────────────────┤
│                    CrawlerFactory                           │
│              根据配置创建平台特定爬虫实例                        │
└─────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────┐
│                 Abstract Layer (抽象层)                       │
├─────────────────────────────────────────────────────────────┤
│  base/base_crawler.py     │  AbstractApiClient              │
│  定义爬虫统一接口          │  定义HTTP客户端接口              │
└─────────────────────────────────────────────────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────┐
│            Platform Implementation Layer (平台实现层)         │
├─────────────────────────────────────────────────────────────┤
│  xhs/        │  douyin/     │  bilibili/    │  weibo/       │
│  kuaishou/   │  tieba/      │  zhihu/       │  ...          │
└─────────────────────────────────────────────────────────────┘
                                │
                        ┌───────┼───────┐
                        ▼       ▼       ▼
┌─────────────────┐ ┌─────────────┐ ┌─────────────────┐
│  Browser Layer  │ │ HTTP Client │ │ Data Store Layer│
│    浏览器层      │ │   HTTP客户端 │ │   数据存储层     │
├─────────────────┤ ├─────────────┤ ├─────────────────┤
│ • Playwright    │ │ • HTTPX     │ │ • SQLite        │
│ • CDP Mode      │ │ • Retry     │ │ • MySQL         │
│ • Proxy         │ │ • Signature │ │ • CSV           │
│ • Anti-detect   │ │ • Validation│ │ • JSON          │
└─────────────────┘ └─────────────┘ └─────────────────┘
                                │
                                ▼
┌─────────────────────────────────────────────────────────────┐
│              Infrastructure Layer (基础设施层)                │
├─────────────────────────────────────────────────────────────┤
│  proxy/         │  cache/          │  tools/               │
│  代理IP池        │  缓存系统         │  工具函数             │
│                │                  │                       │
│  db.py          │  model/          │  var.py               │
│  数据库管理      │  数据模型         │  全局变量             │
└─────────────────────────────────────────────────────────────┘
```

## 🔄 数据流向图

```
用户配置
    │
    ▼
┌─────────┐    ┌──────────┐    ┌─────────┐
│ 配置解析 │───▶│ 工厂创建 │───▶│平台爬虫  │
└─────────┘    └──────────┘    └─────────┘
                                    │
                                    ▼
                             ┌─────────────┐
                             │  浏览器启动  │
                             │ (Playwright) │
                             └─────────────┘
                                    │
                                    ▼
                             ┌─────────────┐
                             │   登录处理   │
                             │ (QR/Phone)  │
                             └─────────────┘
                                    │
                                    ▼
                             ┌─────────────┐
                             │  开始爬取   │
                             │  (Search)   │
                             └─────────────┘
                                    │
                         ┌──────────┼──────────┐
                         ▼          ▼          ▼
                 ┌─────────────┐ ┌─────────┐ ┌─────────┐
                 │   获取列表   │ │ 获取详情 │ │ 获取评论 │
                 │ (Note List) │ │(Detail) │ │(Comment)│
                 └─────────────┘ └─────────┘ └─────────┘
                         │          │          │
                         └──────────┼──────────┘
                                    ▼
                             ┌─────────────┐
                             │  数据提取   │
                             │ (Extractor) │
                             └─────────────┘
                                    │
                                    ▼
                             ┌─────────────┐
                             │  数据验证   │
                             │ (Validation)│
                             └─────────────┘
                                    │
                                    ▼
                             ┌─────────────┐
                             │  数据存储   │
                             │ (Store)     │
                             └─────────────┘
                                    │
                         ┌──────────┼──────────┐
                         ▼          ▼          ▼
                 ┌─────────────┐ ┌─────────┐ ┌─────────┐
                 │   SQLite    │ │  MySQL  │ │CSV/JSON │
                 └─────────────┘ └─────────┘ └─────────┘
```

## 🧩 单平台架构详图 (以小红书为例)

```
XiaoHongShuCrawler (主控制器)
    │
    ├─── Browser Management (浏览器管理)
    │    ├── Standard Mode (标准模式)
    │    │   └── Playwright Chromium
    │    └── CDP Mode (CDP模式)
    │        └── Connect to existing browser
    │
    ├─── Login Handler (登录处理)
    │    ├── QRCode Login (二维码登录)
    │    ├── Phone Login (手机登录)
    │    └── Cookie Login (Cookie登录)
    │
    ├─── HTTP Client (HTTP客户端)
    │    ├── Request Signing (请求签名)
    │    │   ├── X-S (签名)
    │    │   ├── X-T (时间戳)
    │    │   └── X-S-Common (通用参数)
    │    ├── Anti-Crawler (反爬虫)
    │    │   ├── User-Agent Rotation
    │    │   ├── Proxy Support
    │    │   └── Request Throttling
    │    └── Error Handling (错误处理)
    │        ├── Retry Logic
    │        ├── Captcha Detection
    │        └── Rate Limiting
    │
    ├─── Data Extraction (数据提取)
    │    ├── Search Results (搜索结果)
    │    ├── Note Details (笔记详情)
    │    ├── Comments (评论)
    │    └── User Info (用户信息)
    │
    └─── Data Storage (数据存储)
         ├── Store Factory (存储工厂)
         │   ├── SQLite Store
         │   ├── MySQL Store
         │   ├── CSV Store
         │   └── JSON Store
         └── Data Models (数据模型)
             ├── Note Model
             ├── Comment Model
             └── User Model
```

## 🔌 接口与扩展点

### 1. 新平台扩展点

```python
# 需要实现的核心接口
class NewPlatformCrawler(AbstractCrawler):
    async def start(self) -> None:
        """启动爬虫"""
        
    async def search(self) -> None:
        """搜索功能"""
        
    async def launch_browser(self, ...) -> BrowserContext:
        """浏览器启动"""
        
# 可选扩展接口
class NewPlatformClient(AbstractApiClient):
    """HTTP客户端"""
    
class NewPlatformLogin:
    """登录处理"""
    
class NewPlatformExtractor:
    """数据提取"""
```

### 2. 存储扩展点

```python
# 新存储方式扩展
class NewStoreImplement(AbstractStore):
    async def update_note(self, note_item: Dict):
        """存储笔记数据"""
        
    async def update_comment(self, comment_item: Dict):
        """存储评论数据"""
        
    async def update_user(self, user_item: Dict):
        """存储用户数据"""
```

### 3. 配置扩展点

```python
# config/new_platform_config.py
NEW_PLATFORM_CONFIG = {
    "base_url": "https://api.newplatform.com",
    "search_endpoint": "/api/search",
    "detail_endpoint": "/api/detail",
    # ... 平台特定配置
}
```

## 📦 模块依赖关系

```
main.py
├── config (配置模块)
│   ├── base_config.py
│   └── platform_configs/
├── base (抽象模块)
│   └── base_crawler.py
├── media_platform (平台实现模块)
│   ├── xhs/
│   │   ├── core.py ──┐
│   │   ├── client.py │ (循环依赖通过接口解决)
│   │   ├── login.py  │
│   │   └── help.py ──┘
│   └── other_platforms/
├── store (存储模块)
│   └── xhs/
│       ├── __init__.py (工厂)
│       └── xhs_store_impl.py
├── tools (工具模块)
│   ├── utils.py
│   └── cdp_browser.py
├── proxy (代理模块)
├── cache (缓存模块)
└── db.py (数据库模块)
```

## 🎯 设计原则体现

### 1. 单一职责原则 (SRP)
- 每个类只负责一个功能
- `XiaoHongShuCrawler`：爬虫控制
- `XiaoHongShuClient`：HTTP通信
- `XiaoHongShuLogin`：登录处理

### 2. 开闭原则 (OCP)
- 对扩展开放：可以轻松添加新平台
- 对修改关闭：不需要修改现有代码

### 3. 里氏替换原则 (LSP)
- 所有平台爬虫都可以替换`AbstractCrawler`
- 所有存储实现都可以替换`AbstractStore`

### 4. 接口隔离原则 (ISP)
- 不同的接口用于不同的功能
- `AbstractCrawler`、`AbstractApiClient`、`AbstractStore`

### 5. 依赖倒置原则 (DIP)
- 高层模块不依赖低层模块，都依赖抽象
- `CrawlerFactory`依赖`AbstractCrawler`接口

## 🚀 性能与可扩展性

### 1. 性能优化点
- **异步编程**：全面使用`async/await`
- **连接池**：数据库连接复用
- **缓存机制**：减少重复请求
- **请求限流**：避免被封禁

### 2. 可扩展性设计
- **工厂模式**：便于添加新平台
- **策略模式**：支持多种存储方式
- **插件化**：模块化的设计便于扩展
- **配置驱动**：运行时行为可配置

### 3. 监控与调试
- **结构化日志**：使用`utils.logger`
- **错误追踪**：异常信息完整记录
- **性能监控**：关键操作耗时记录
- **数据统计**：爬取进度和结果统计

---

通过这个架构图，你可以清晰地看到MediaCrawler的整体设计思路和各个组件之间的关系。这种模块化、可扩展的设计让项目具有很好的维护性和扩展性。