-- 学生：学号保留前导零，使用文本主键。
CREATE TABLE IF NOT EXISTS students (
    student_id TEXT NOT NULL PRIMARY KEY CHECK (length(trim(student_id)) > 0),
    name TEXT NOT NULL CHECK (length(trim(name)) > 0),
    class_name TEXT,
    email TEXT,
    phone TEXT
);

-- 项目：名额为正整数；默认名额尚待用户确认，因此不设默认值。
CREATE TABLE IF NOT EXISTS projects (
    project_id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    description TEXT,
    teacher TEXT,
    deadline TEXT,
    capacity INTEGER NOT NULL CHECK (typeof(capacity) = 'integer' AND capacity > 0)
);

-- 同一学生对同一项目只能建立一条选题关系。
CREATE TABLE IF NOT EXISTS enrollments (
    student_id TEXT NOT NULL,
    project_id INTEGER NOT NULL,
    role TEXT DEFAULT 'member',
    joined_at TEXT,
    PRIMARY KEY (student_id, project_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id)
);

CREATE TABLE IF NOT EXISTS tasks (
    task_id INTEGER PRIMARY KEY AUTOINCREMENT,
    project_id INTEGER NOT NULL,
    title TEXT NOT NULL CHECK (length(trim(title)) > 0),
    owner_id TEXT,
    status TEXT NOT NULL DEFAULT 'todo'
        CHECK (status IN ('todo', 'doing', 'done')),
    due_date TEXT,
    FOREIGN KEY (project_id) REFERENCES projects(project_id),
    FOREIGN KEY (owner_id) REFERENCES students(student_id)
);

-- 复合主键保证每名学生在同一项目至多一条成绩；基础版不提供成绩录入界面。
CREATE TABLE IF NOT EXISTS grades (
    project_id INTEGER NOT NULL,
    student_id TEXT NOT NULL,
    score REAL,
    comment TEXT,
    PRIMARY KEY (project_id, student_id),
    FOREIGN KEY (project_id) REFERENCES projects(project_id),
    FOREIGN KEY (student_id) REFERENCES students(student_id)
);
