-- 智能学术助手数据库初始化脚本
CREATE DATABASE IF NOT EXISTS academic_assistant DEFAULT CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE academic_assistant;

-- 文献表
CREATE TABLE IF NOT EXISTS papers (
    id INT AUTO_INCREMENT PRIMARY KEY,
    filename VARCHAR(255) NOT NULL COMMENT '原始文件名',
    filepath VARCHAR(512) NOT NULL COMMENT '服务器存储路径',
    title VARCHAR(512) COMMENT '论文标题（LLM抽取）',
    authors VARCHAR(512) COMMENT '作者',
    pub_year VARCHAR(20) COMMENT '发表年份',
    journal VARCHAR(255) COMMENT '期刊/会议名称',
    keywords VARCHAR(512) COMMENT '关键词（逗号分隔）',
    research_method TEXT COMMENT '研究方法',
    conclusion TEXT COMMENT '核心结论',
    raw_text LONGTEXT COMMENT '全文提取的纯文本',
    chroma_collection VARCHAR(128) COMMENT '对应ChromaDB集合名',
    upload_time DATETIME DEFAULT CURRENT_TIMESTAMP COMMENT '上传时间',
    status ENUM('processing', 'ready', 'error') DEFAULT 'processing' COMMENT '处理状态'
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='上传的学术文献';

-- 摘要表
CREATE TABLE IF NOT EXISTS summaries (
    id INT AUTO_INCREMENT PRIMARY KEY,
    paper_id INT NOT NULL COMMENT '关联文献ID',
    summary_text TEXT NOT NULL COMMENT '生成的摘要内容',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='文献摘要';

-- 对话会话表
CREATE TABLE IF NOT EXISTS chat_sessions (
    id INT AUTO_INCREMENT PRIMARY KEY,
    paper_id INT NOT NULL COMMENT '关联文献ID',
    session_name VARCHAR(255) DEFAULT '新对话' COMMENT '会话名称',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='问答会话';

-- 对话历史表
CREATE TABLE IF NOT EXISTS chat_messages (
    id INT AUTO_INCREMENT PRIMARY KEY,
    session_id INT NOT NULL COMMENT '关联会话ID',
    role ENUM('user', 'assistant') NOT NULL COMMENT '消息角色',
    content TEXT NOT NULL COMMENT '消息内容',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (session_id) REFERENCES chat_sessions(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='对话消息记录';

-- 推荐文献表
CREATE TABLE IF NOT EXISTS recommendations (
    id INT AUTO_INCREMENT PRIMARY KEY,
    paper_id INT NOT NULL COMMENT '源文献ID',
    rec_title VARCHAR(512) NOT NULL COMMENT '推荐文献标题',
    rec_authors VARCHAR(512) COMMENT '推荐文献作者',
    rec_year VARCHAR(20) COMMENT '发表年份',
    rec_source VARCHAR(255) COMMENT '来源期刊/会议',
    rec_url VARCHAR(1024) COMMENT '知网链接',
    reason TEXT COMMENT 'LLM生成的推荐理由',
    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paper_id) REFERENCES papers(id) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='推荐文献记录';
