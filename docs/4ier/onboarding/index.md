# MediaCrawler 开发者入门导航

## 👋 欢迎

欢迎来到MediaCrawler项目！这是一个专门为开发者设计的入门指南，帮助你快速理解和掌握这个多平台社交媒体爬虫项目。

## 📚 文档导航

### 🚀 快速开始
1. **[完整入门指南](./README.md)** - 从零到一的完整指南
   - 项目概述与技术栈
   - 整体架构设计
   - 核心组件详解
   - 开发环境配置
   - 常见问题解答

### 🔍 深度解析
2. **[关键代码片段详解](./key-code-snippets.md)** - 5个核心代码片段深度解析
   - 工厂模式：统一平台管理
   - 抽象基类：定义统一接口
   - 浏览器启动：多模式支持
   - 数据存储工厂：多格式支持
   - HTTP客户端：反爬虫机制

### 🏗️ 架构设计
3. **[架构图解](./architecture-diagram.md)** - 可视化架构设计
   - 系统整体架构图
   - 数据流向图
   - 单平台架构详图
   - 模块依赖关系
   - 设计原则体现

## 📖 学习路径建议

### 🎯 新手路径 (1-2天)
```
1. 阅读README.md (项目概述部分)
   ↓
2. 配置开发环境
   ↓ 
3. 运行示例程序
   ↓
4. 浏览架构图，理解整体设计
```

### 🚀 进阶路径 (3-5天)
```
1. 深入阅读关键代码片段
   ↓
2. 分析小红书平台实现
   ↓
3. 尝试修改配置和功能
   ↓
4. 理解数据存储机制
```

### 🏆 专家路径 (1-2周)
```
1. 研究反爬虫技术实现
   ↓
2. 尝试添加新的平台支持
   ↓
3. 优化现有代码性能
   ↓
4. 贡献代码到项目
```

## 🛠️ 快速上手指令

```bash
# 1. 环境准备
uv sync
uv run playwright install

# 2. 基础配置 (config/base_config.py)
PLATFORM = "xhs"
KEYWORDS = "你的搜索关键词"
SAVE_DATA_OPTION = "sqlite"

# 3. 运行爬虫
uv run main.py --platform xhs --lt qrcode --type search
```

## 📋 核心概念速查

| 概念 | 说明 | 文件位置 |
|------|------|----------|
| **CrawlerFactory** | 工厂类，创建平台爬虫 | `main.py:29-47` |
| **AbstractCrawler** | 爬虫抽象基类 | `base/base_crawler.py` |
| **XiaoHongShuCrawler** | 小红书爬虫实现 | `media_platform/xhs/core.py` |
| **XiaoHongShuClient** | 小红书HTTP客户端 | `media_platform/xhs/client.py` |
| **XhsStoreFactory** | 存储工厂类 | `store/xhs/__init__.py` |
| **登录处理** | 多种登录方式支持 | `media_platform/xhs/login.py` |
| **反爬虫机制** | 签名、重试、代理 | `media_platform/xhs/client.py` |

## 🎯 关键技术点

### 🔧 技术栈
- **Python 3.9+** + **AsyncIO**
- **Playwright** 浏览器自动化
- **HTTPX** 异步HTTP客户端
- **SQLite/MySQL** 数据存储
- **Pydantic** 数据验证

### 🏗️ 设计模式
- **工厂模式**：平台和存储创建
- **策略模式**：多种实现方式
- **抽象工厂**：统一接口定义
- **模板方法**：通用流程定义

### 🛡️ 反爬虫技术
- **请求签名**：动态生成签名参数
- **代理池**：轮换IP地址
- **请求限流**：控制访问频率
- **浏览器环境**：模拟真实用户

## 🔗 重要链接

### 📖 项目文档
- [项目主README](../../../README.md)
- [配置文档](../../../config/)
- [数据库结构](../../../schema/)

### 🛠️ 开发工具
- [Playwright文档](https://playwright.dev/python/)
- [AsyncIO指南](https://docs.python.org/3/library/asyncio.html)
- [HTTPX文档](https://www.python-httpx.org/)

### 🎓 学习资源
- [Python异步编程](https://realpython.com/async-io-python/)
- [设计模式](https://refactoring.guru/design-patterns)
- [反爬虫技术](https://github.com/topics/anti-spider)

## 💡 开发技巧

### 🔍 调试技巧
```python
# 1. 启用详细日志
HEADLESS = False  # 显示浏览器
utils.logger.setLevel(logging.DEBUG)

# 2. 单步调试
import pdb; pdb.set_trace()

# 3. 检查请求
print(response.text)
print(response.headers)
```

### 🚀 性能优化
```python
# 1. 调整并发数
MAX_CONCURRENCY_NUM = 1  # 避免被限制

# 2. 增加延迟
CRAWLER_MAX_SLEEP_SEC = 5  # 降低请求频率

# 3. 启用代理
ENABLE_IP_PROXY = True
```

### 🛡️ 稳定性保障
```python
# 1. 错误重试
@retry(stop=stop_after_attempt(3))

# 2. 异常处理
try:
    result = await api_call()
except Exception as e:
    logger.error(f"API调用失败: {e}")

# 3. 资源清理
async with browser_context:
    # 确保资源正确释放
    pass
```

## 🚨 注意事项

### ⚖️ 法律合规
- 本项目仅供学习和研究使用
- 遵守目标平台的服务条款
- 控制访问频率，避免给平台造成负担
- 不得用于商业用途或恶意行为

### 🔒 安全建议
- 不要在公共代码中硬编码敏感信息
- 使用配置文件管理密钥和Cookie
- 定期更新依赖包的安全版本
- 注意保护用户隐私数据

### 🎯 最佳实践
- 遵循项目的代码风格和规范
- 为新功能编写测试用例
- 及时更新文档和注释
- 提交代码前进行充分测试

## 🤝 贡献指南

### 📝 代码贡献
1. Fork项目到你的GitHub
2. 创建功能分支
3. 编写代码和测试
4. 提交Pull Request
5. 等待代码review

### 📚 文档贡献
1. 发现文档问题或缺失
2. 在相应文件中补充内容
3. 确保文档格式规范
4. 提交文档更新

### 🐛 问题报告
1. 搜索现有issues
2. 描述问题重现步骤
3. 提供错误日志和环境信息
4. 建议可能的解决方案

## 📞 获取帮助

### 💬 社区支持
- GitHub Issues：技术问题讨论
- 项目Wiki：详细文档和FAQ
- 代码注释：内联文档说明

### 📧 联系方式
- 项目维护者：查看README中的联系信息
- 技术讨论：通过GitHub Issues
- 紧急问题：查看项目主页的联系方式

---

## 🎉 开始你的MediaCrawler之旅！

现在你已经有了完整的入门指南，建议按照以下顺序开始学习：

1. **首先**：阅读 [README.md](./README.md) 了解整体架构
2. **然后**：查看 [关键代码片段](./key-code-snippets.md) 理解核心实现
3. **接着**：研究 [架构图解](./architecture-diagram.md) 掌握设计思路
4. **最后**：动手实践，运行和修改代码

记住，最好的学习方式就是动手实践。现在就开始配置环境，运行你的第一个爬虫吧！

🚀 **Happy Coding!**