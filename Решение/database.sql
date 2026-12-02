-- Задания 4 и 5. База exam_pm05
CREATE DATABASE IF NOT EXISTS exam_pm05 CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
USE exam_pm05;

CREATE TABLE IF NOT EXISTS users (
    id INT AUTO_INCREMENT PRIMARY KEY,
    login VARCHAR(50) UNIQUE NOT NULL,
    password_hash VARCHAR(64) NOT NULL,
    role VARCHAR(20) NOT NULL,
    failed_attempts INT NOT NULL DEFAULT 0,
    is_blocked TINYINT NOT NULL DEFAULT 0
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

CREATE TABLE IF NOT EXISTS notes (
    id INT AUTO_INCREMENT PRIMARY KEY,
    title VARCHAR(255) NOT NULL,
    content TEXT NOT NULL,
    id_user INT NOT NULL,
    created_at DATE NOT NULL,
    FOREIGN KEY (id_user) REFERENCES users(id)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4;

-- admin / admin123, user25 / user123, user10 / user123
INSERT INTO users (login, password_hash, role) VALUES
('admin', SHA2('admin123', 256), 'Администратор'),
('user25', SHA2('user123', 256), 'Пользователь'),
('user10', SHA2('user123', 256), 'Пользователь');

INSERT INTO notes (title, content, id_user, created_at) VALUES
('Конференция ИТ', 'Подготовить доклад о развитии информационных систем.', 2, '2027-03-15'),
('Экзамен ПМ.05', 'Повторить разработку модулей и интеграцию API.', 2, '2027-03-10'),
('Совещание', 'Обсудить техническое задание с группой.', 3, '2027-02-28'),
('Отчёт', 'Собрать данные для ежемесячного отчёта.', 1, '2027-03-01'),
('План на неделю', 'Составить список задач и сроков их выполнения.', 3, '2027-03-12');
