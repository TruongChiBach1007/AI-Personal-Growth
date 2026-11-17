-- Chạy 1 lần khi container MySQL khởi tạo lần đầu: tạo thêm database cho test
CREATE DATABASE IF NOT EXISTS personal_os_test CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
GRANT ALL PRIVILEGES ON personal_os_test.* TO 'posuser'@'%';
FLUSH PRIVILEGES;