# 配置说明

## config.json

主配置文件，包含 LLM、数据库、导出设置。

```json
{
  "llm": {
    "provider": "qwen",
    "api_key": "sk-xxxxx",
    "model": "qwen-plus",
    "temperature": 0.3
  },
  "database": {
    "host": "localhost",
    "port": 3306,
    "user": "readonly_user",
    "password": "your_password",
    "database": "your_database"
  },
  "export": {
    "max_rows": 10000,
    "output_dir": "./exports"
  }
}
```

### 配置项说明

| 字段 | 说明 | 可选值/示例 |
|------|------|--------------|
| llm.provider | LLM 提供商 | qwen / deepseek / zhipu |
| llm.api_key | API 密钥 | 从对应平台获取 |
| llm.model | 模型名称 | qwen-plus / deepseek-chat / glm-4 |
| llm.temperature | 温度参数 | 0-1，SQL 建议用低值 |
| database.host | 数据库地址 | localhost 或 IP |
| database.port | 数据库端口 | 3306 (MySQL) |
| database.user | 只读用户 | 建议创建专用只读账号 |
| database.password | 密码 | 数据库密码 |
| database.database | 数据库名称 | 要连接的数据库名 |
| export.max_rows | 最大导出行数 | 防止查询过大 |
| export.output_dir | 导出目录 | Excel 文件保存位置 |

## .env

敏感信息（可选，也可直接写在 config.json）

```bash
LLM_API_KEY=sk-xxxxx
DB_PASSWORD=your_password
```

---

# LLM 提供商配置

## 通义千问（Qwen）

```json
{
  "llm": {
    "provider": "qwen",
    "api_key": "sk-xxxxxxxx",
    "model": "qwen-plus",
    "temperature": 0.3
  }
}
```

**获取 API Key**: https://dashscope.console.aliyun.com/

## DeepSeek

```json
{
  "llm": {
    "provider": "deepseek",
    "api_key": "sk-xxxxxxxx",
    "model": "deepseek-chat",
    "temperature": 0.3
  }
}
```

**获取 API Key**: https://platform.deepseek.com/

## 智谱 GLM

```json
{
  "llm": {
    "provider": "zhipu",
    "api_key": "xxxxxxxx.xxxxxxxx",
    "model": "glm-4",
    "temperature": 0.3
  }
}
```

**获取 API Key**: https://open.bigmodel.cn/

---

# 切换模型

只需修改 `config.json` 中的 `provider` 字段：

```json
"provider": "deepseek"  // 从 qwen 切换到 deepseek
```

重启应用即可生效。
