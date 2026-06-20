# 智能学术助手

基于千问3大语言模型的智能学术文献处理系统。

## 环境要求

- Python 3.10+
- Node.js 18+
- MySQL 8.0+

## 快速启动

### 1. 初始化数据库

在 MySQL 中执行：
```sql
source backend/database/init.sql
```

### 2. 启动后端

```bash
cd backend
python -m venv venv
venv\Scripts\activate       # Windows
pip install -r requirements.txt
# 修改 .env 中的 DB_PASSWORD 为你的MySQL密码
venv\Scripts\python.exe -m uvicorn main:app --port 8000
```

后端启动后访问 http://localhost:8000/docs 查看接口文档。

### 3. 启动前端

```bash
cd frontend
npm install
npm run dev
```

前端访问 http://localhost:5173

## 配置说明

编辑 `backend/.env`：

| 变量 | 说明 |
|------|------|
| `DASHSCOPE_API_KEY` | 阿里云百炼 API Key |
| `LLM_MODEL` | 模型名称 |
| `DB_PASSWORD` | MySQL密码 |
| `DB_NAME` | 数据库名（默认 academic_assistant） |

## 项目结构

```
├── backend/
│   ├── api/            # FastAPI路由
│   ├── database/       # 数据库模型与连接
│   ├── services/       # 业务逻辑（PDF解析/LLM/RAG/知网）
│   ├── main.py         # 启动入口
│   └── .env            # 环境变量配置
└── frontend/
    └── src/
        ├── views/      # 页面（首页/文献详情页）
        ├── components/ # 组件（Chat/推荐面板）
        ├── api/        # 接口封装
        └── router/     # 路由配置
```
