# MediaCrawler 开发者入门指南

## 📋 目录
1. [项目概述](#项目概述)
2. [整体架构](#整体架构)
3. [核心组件](#核心组件)
4. [数据流](#数据流)
5. [关键代码片段解析](#关键代码片段解析)
6. [开发环境配置](#开发环境配置)
7. [添加新平台](#添加新平台)
8. [常见问题](#常见问题)

## 项目概述

MediaCrawler 是一个多平台社交媒体数据采集工具，支持小红书、抖音、快手、B站、微博、贴吧、知乎等主流平台。

### 核心特性
- 🎯 **多平台支持**：统一接口，支持7个主流社交平台
- 🔐 **多种登录方式**：二维码、手机号、Cookie登录
- 🗄️ **多种存储格式**：SQLite、MySQL、CSV、JSON
- 🕷️ **反爬虫机制**：IP代理池、请求间隔控制、浏览器指纹处理
- 🖥️ **浏览器自动化**：基于Playwright，支持CDP模式

### 技术栈
- **Python 3.9+**
- **Playwright**：浏览器自动化
- **AsyncIO**：异步编程
- **SQLite/MySQL**：数据存储
- **HTTPX**：HTTP客户端
- **Pydantic**：数据验证

## 整体架构

```mermaid
graph TB
    A[main.py 入口] --> B[CrawlerFactory 工厂类]
    B --> C[Platform Crawler 平台爬虫]
    
    C --> D[Browser Manager 浏览器管理]
    C --> E[API Client HTTP客户端]
    C --> F[Login Handler 登录处理]
    C --> G[Data Extractor 数据提取]
    
    E --> H[Data Store 数据存储]
    H --> I[SQLite/MySQL/CSV/JSON]
    
    D --> J[Playwright Browser]
    D --> K[CDP Browser]
    
    L[Config 配置系统] --> C
    M[Proxy Pool 代理池] --> E
    N[Cache 缓存系统] --> E
```

### 设计模式

1. **工厂模式（Factory Pattern）**
   - `CrawlerFactory`：根据配置创建不同平台的爬虫实例
   - `XhsStoreFactory`：根据配置创建不同的数据存储实现

2. **策略模式（Strategy Pattern）**
   - 不同平台有不同的数据提取和存储策略
   - 支持多种登录方式的切换

3. **抽象工厂模式（Abstract Factory Pattern）**
   - `AbstractCrawler`：定义所有平台爬虫的通用接口
   - `AbstractApiClient`：定义HTTP客户端的通用接口

## 核心组件

### 1. 入口层（Entry Layer）
```
main.py              # 应用入口点
├── cmd_arg.py       # 命令行参数解析
└── config/          # 配置管理
```

### 2. 抽象层（Abstract Layer）
```
base/
├── base_crawler.py  # 爬虫抽象基类
└── AbstractApiClient # HTTP客户端抽象基类
```

### 3. 平台实现层（Platform Implementation Layer）
```
media_platform/
├── xhs/            # 小红书实现
├── douyin/         # 抖音实现
├── bilibili/       # B站实现
├── weibo/          # 微博实现
├── kuaishou/       # 快手实现
├── tieba/          # 贴吧实现
└── zhihu/          # 知乎实现
```

每个平台包含：
- `core.py`：核心爬虫逻辑（继承AbstractCrawler）
- `client.py`：HTTP API客户端
- `login.py`：登录处理
- `field.py`：数据字段定义
- `exception.py`：异常定义
- `help.py`：辅助函数

### 4. 数据存储层（Data Storage Layer）
```
store/
├── xhs/            # 小红书数据存储
├── douyin/         # 抖音数据存储
└── ...
```

每个平台的存储实现：
- `xhs_store_impl.py`：存储接口实现（CSV、JSON、SQLite、MySQL）
- `xhs_store_media.py`：媒体文件存储

### 5. 基础设施层（Infrastructure Layer）
```
├── db.py           # 数据库连接管理
├── async_db.py     # 异步MySQL连接
├── proxy/          # 代理IP池
├── cache/          # 缓存系统
├── tools/          # 工具函数
└── model/          # 数据模型
```

## 数据流

### 1. 启动流程
```
main.py 
→ 解析命令行参数 
→ 初始化配置 
→ 初始化数据库 
→ 创建爬虫实例（Factory）
→ 启动爬虫
```

### 2. 爬虫执行流程
```
Crawler.start()
→ 创建浏览器上下文
→ 初始化HTTP客户端
→ 执行登录流程
→ 开始搜索/详情爬取
→ 数据提取与存储
→ 清理资源
```

### 3. 数据处理流程
```
HTTP Response 
→ Extractor 数据提取
→ Model 数据验证
→ Store 数据存储
→ Database/File
```

## 关键代码片段解析

### 代码片段 1：工厂模式的实现
**文件**：`main.py:29-47`

```python
class CrawlerFactory:
    CRAWLERS = {
        "xhs": XiaoHongShuCrawler,
        "dy": DouYinCrawler,
        "ks": KuaishouCrawler,
        "bili": BilibiliCrawler,
        "wb": WeiboCrawler,
        "tieba": TieBaCrawler,
        "zhihu": ZhihuCrawler,
    }

    @staticmethod
    def create_crawler(platform: str) -> AbstractCrawler:
        crawler_class = CrawlerFactory.CRAWLERS.get(platform)
        if not crawler_class:
            raise ValueError(
                "Invalid Media Platform Currently only supported xhs or dy or ks or bili ..."
            )
        return crawler_class()
```

**解析**：
- 使用字典映射平台标识符到具体实现类
- 提供统一的创建接口，支持新平台的扩展
- 返回抽象类型，确保接口一致性
- 这种设计让添加新平台变得非常简单

### 代码片段 2：抽象爬虫基类定义
**文件**：`base/base_crawler.py:17-43`

```python
class AbstractCrawler(ABC):

    @abstractmethod
    async def start(self):
        """start crawler"""
        pass

    @abstractmethod
    async def search(self):
        """search"""
        pass

    @abstractmethod
    async def launch_browser(self, chromium: BrowserType, 
                           playwright_proxy: Optional[Dict], 
                           user_agent: Optional[str], 
                           headless: bool = True) -> BrowserContext:
        """launch browser"""
        pass
```

**解析**：
- 定义了所有平台爬虫必须实现的核心接口
- 使用ABC（Abstract Base Class）确保子类实现所有抽象方法
- 异步方法设计，支持高并发
- 规范化了浏览器启动接口

### 代码片段 3：小红书爬虫的启动逻辑
**文件**：`media_platform/xhs/core.py:55-81`

```python
async def start(self) -> None:
    playwright_proxy_format, httpx_proxy_format = None, None
    if config.ENABLE_IP_PROXY:
        ip_proxy_pool = await create_ip_pool(config.IP_PROXY_POOL_COUNT, enable_validate_ip=True)
        ip_proxy_info: IpInfoModel = await ip_proxy_pool.get_proxy()
        playwright_proxy_format, httpx_proxy_format = utils.format_proxy_info(ip_proxy_info)

    async with async_playwright() as playwright:
        # 根据配置选择启动模式
        if config.ENABLE_CDP_MODE:
            utils.logger.info("[XiaoHongShuCrawler] 使用CDP模式启动浏览器")
            self.browser_context = await self.launch_browser_with_cdp(
                playwright, playwright_proxy_format, self.user_agent, headless=config.CDP_HEADLESS,
            )
        else:
            utils.logger.info("[XiaoHongShuCrawler] 使用标准模式启动浏览器")
            chromium = playwright.chromium
            self.browser_context = await self.launch_browser(
                chromium, playwright_proxy_format, self.user_agent, headless=config.HEADLESS,
            )
```

**解析**：
- 展示了完整的浏览器启动流程
- 支持代理IP池的动态获取和配置
- 支持两种浏览器模式：标准模式和CDP模式
- 使用配置驱动的设计，便于运行时调整

### 代码片段 4：数据存储工厂模式
**文件**：`store/xhs/__init__.py:25-30`

```python
class XhsStoreFactory:
    STORES = {
        "csv": XhsCsvStoreImplement,
        "db": XhsDbStoreImplement,
        "json": XhsJsonStoreImplement,
        "sqlite": XhsSqliteStoreImplement,
    }
```

**解析**：
- 为不同存储格式提供统一接口
- 支持CSV、JSON、SQLite、MySQL多种存储方式
- 便于根据需求切换存储方式
- 每种存储都有独立的实现类

### 代码片段 5：HTTP客户端的签名机制
**文件**：`media_platform/xhs/client.py:56-60`

```python
async def _pre_headers(self, url: str, data=None) -> Dict:
    """
    请求头参数签名
    Args:
        url: 请求URL
        data: 请求数据
    """
    # 这里会调用sign函数生成签名参数
    # 用于绕过平台的反爬虫检测
```

**解析**：
- 实现了请求签名机制，用于反反爬虫
- 每个平台都有自己的签名算法
- 通过浏览器环境获取必要的签名参数
- 这是突破API限制的关键技术

## 开发环境配置

### 1. 环境准备
```bash
# 1. Python 3.9+
python --version

# 2. 安装uv包管理器
curl -LsSf https://astral.sh/uv/install.sh | sh

# 3. 同步依赖
uv sync

# 4. 安装浏览器
uv run playwright install
```

### 2. 配置文件
主要配置在 `config/base_config.py`：
```python
PLATFORM = "xhs"                    # 平台选择
KEYWORDS = "AI招聘"                  # 搜索关键词
LOGIN_TYPE = "qrcode"               # 登录方式
SAVE_DATA_OPTION = "sqlite"         # 存储方式
CRAWLER_MAX_NOTES_COUNT = 200       # 爬取数量限制
ENABLE_IP_PROXY = False             # 是否启用代理
HEADLESS = False                    # 是否无头模式
```

### 3. 数据库初始化
```bash
# MySQL数据库（可选）
uv run db.py

# SQLite会自动创建
```

## 添加新平台

### 1. 创建平台目录
```bash
mkdir media_platform/newplatform
```

### 2. 实现必要文件
```python
# core.py - 继承AbstractCrawler
class NewPlatformCrawler(AbstractCrawler):
    async def start(self):
        # 实现启动逻辑
        pass
    
    async def search(self):
        # 实现搜索逻辑
        pass
    
    async def launch_browser(self, chromium, proxy, user_agent, headless=True):
        # 实现浏览器启动逻辑
        pass

# client.py - HTTP API客户端
class NewPlatformClient(AbstractApiClient):
    # 实现API调用逻辑
    pass

# login.py - 登录处理
class NewPlatformLogin:
    # 实现登录逻辑
    pass
```

### 3. 添加到工厂类
```python
# main.py
class CrawlerFactory:
    CRAWLERS = {
        "xhs": XiaoHongShuCrawler,
        # ... 其他平台
        "newplatform": NewPlatformCrawler,  # 添加新平台
    }
```

### 4. 创建数据存储
```python
# store/newplatform/
# 实现对应的存储逻辑
```

## 常见问题

### Q1: 如何调试登录问题？
A: 设置 `HEADLESS = False`，观察浏览器行为。检查登录日志。

### Q2: 遇到反爬虫限制怎么办？
A: 
- 增加 `CRAWLER_MAX_SLEEP_SEC` 间隔时间
- 启用 `ENABLE_IP_PROXY` 代理池
- 使用 `ENABLE_CDP_MODE` CDP模式

### Q3: 数据存储失败？
A: 检查数据库连接配置，确认表结构是否正确创建。

### Q4: 如何扩展新的数据字段？
A: 修改对应平台的 `model/` 中的数据模型，更新存储实现。

### Q5: 如何处理平台API变更？
A: 主要需要更新：
- `client.py` 中的API接口
- `help.py` 中的数据解析逻辑
- 签名算法（如果有变化）

## 项目结构速览

```
MediaCrawler/
├── main.py                 # 入口文件
├── config/                 # 配置目录
│   ├── base_config.py     # 主配置文件
│   └── *_config.py        # 各平台配置
├── base/                  # 抽象基类
│   └── base_crawler.py    # 爬虫抽象类
├── media_platform/        # 平台实现
│   ├── xhs/              # 小红书
│   ├── douyin/           # 抖音
│   └── ...               # 其他平台
├── store/                # 数据存储
├── model/                # 数据模型
├── tools/                # 工具函数
├── proxy/                # 代理池
├── cache/                # 缓存
├── db.py                 # 数据库管理
└── schema/               # 数据库结构
```

---

🎉 **恭喜！** 现在你已经了解了MediaCrawler的核心架构和实现原理。建议从小红书平台开始深入学习，它是实现最完整的参考平台。

如有问题，请查看源码注释或联系项目维护者。