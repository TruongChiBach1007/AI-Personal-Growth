"""
Tiện ích Sao lưu (Backup) và Khôi phục (Restore) Database MySQL 8 / TiDB Cloud (Ngày 10 - 11, 20 - 21).
Hỗ trợ tự động cả 3 trường hợp:
  1. `mysqldump` / `mysql` đã có sẵn trong PATH.
  2. Tự dò tìm `mysqldump.exe` / `mysql.exe` trong thư mục cài đặt MySQL trên Windows.
  3. Chạy qua Docker container `personal_os_mysql` nếu máy không cài MySQL client.

Cách dùng:
  - Tạo bản sao lưu:
      python -m db.backup_restore backup --output db/backups/demo_final.sql
  - Khôi phục từ file backup:
      python -m db.backup_restore restore --input db/backups/demo_final.sql
"""
import argparse
import glob
import os
import shutil
import subprocess
import sys
from datetime import datetime
from typing import Dict, List, Optional

from sqlalchemy.engine import make_url

sys.path.insert(0, os.path.realpath(os.path.join(os.path.dirname(__file__), "..")))
from app.core.config import settings

DEFAULT_CONTAINER = "personal_os_mysql"
BACKUP_DIR = os.path.join(os.path.dirname(__file__), "backups")


def find_mysql_binary(tool_name: str) -> Optional[str]:
    """Tìm đường dẫn tới mysqldump hoặc mysql trên PATH hoặc thư mục cài đặt Windows."""
    found = shutil.which(tool_name)
    if found:
        return found

    if os.name == "nt":
        patterns = [
            rf"C:\Program Files\MySQL\MySQL Server *\bin\{tool_name}.exe",
            rf"C:\Program Files (x86)\MySQL\MySQL Server *\bin\{tool_name}.exe",
            rf"C:\xampp\mysql\bin\{tool_name}.exe",
            rf"C:\laragon\bin\mysql\*\bin\{tool_name}.exe",
        ]
        for pattern in patterns:
            matches = sorted(glob.glob(pattern), reverse=True)
            if matches:
                return matches[0]
    return None


def parse_mysql_url(db_url: Optional[str] = None) -> Dict[str, str]:
    """Tách thông tin kết nối từ DATABASE_URL."""
    url = make_url(db_url or settings.DATABASE_URL)
    if not url.drivername.startswith("mysql"):
        raise ValueError(f"Chỉ hỗ trợ sao lưu MySQL, URL hiện tại là: {url.drivername}")
    return {
        "host": url.host or "localhost",
        "port": str(url.port or 3306),
        "user": url.username or "root",
        "password": url.password or "",
        "database": url.database or "personal_os",
    }


def build_mysqldump_cmd(
    conn_info: Dict[str, str],
    use_docker: bool = False,
    container_name: str = DEFAULT_CONTAINER,
    binary_path: str = "mysqldump",
    include_single_transaction: Optional[bool] = None,
) -> List[str]:
    """Dựng câu lệnh mysqldump chuẩn utf8mb4, tương thích cả MySQL 8 local lẫn TiDB Cloud."""
    is_tidb = "tidbcloud.com" in conn_info.get("host", "").lower()
    use_single_tx = (
        (not is_tidb)
        if include_single_transaction is None
        else include_single_transaction
    )

    base_args = [
        binary_path,
        f"-u{conn_info['user']}",
    ]
    if use_single_tx:
        base_args.append("--single-transaction")
    else:
        base_args.extend(["--skip-lock-tables", "--set-gtid-purged=OFF"])

    base_args.extend(
        [
            "--routines",
            "--triggers",
            "--default-character-set=utf8mb4",
            "--no-tablespaces",
        ]
    )

    if use_docker:
        cmd = ["docker", "exec", "-i"]
        if conn_info["password"]:
            cmd.extend(["-e", f"MYSQL_PWD={conn_info['password']}"])
        cmd.append(container_name)
        cmd.extend(base_args)
        cmd.append(conn_info["database"])
        return cmd

    cmd = list(base_args)
    cmd.extend([f"-h{conn_info['host']}", f"-P{conn_info['port']}"])
    cmd.append(conn_info["database"])
    return cmd


def build_mysql_restore_cmd(
    conn_info: Dict[str, str],
    use_docker: bool = False,
    container_name: str = DEFAULT_CONTAINER,
    binary_path: str = "mysql",
) -> List[str]:
    """Dựng câu lệnh mysql để nạp lại file dump."""
    base_args = [
        binary_path,
        f"-u{conn_info['user']}",
        "--default-character-set=utf8mb4",
    ]
    if use_docker:
        cmd = ["docker", "exec", "-i"]
        if conn_info["password"]:
            cmd.extend(["-e", f"MYSQL_PWD={conn_info['password']}"])
        cmd.append(container_name)
        cmd.extend(base_args)
        cmd.append(conn_info["database"])
        return cmd

    cmd = list(base_args)
    cmd.extend([f"-h{conn_info['host']}", f"-P{conn_info['port']}"])
    cmd.append(conn_info["database"])
    return cmd


def backup_database(
    output_path: Optional[str] = None,
    container_name: str = DEFAULT_CONTAINER,
) -> str:
    conn = parse_mysql_url()
    os.makedirs(BACKUP_DIR, exist_ok=True)
    if not output_path:
        ts = datetime.now().strftime("%Y%m%d_%H%M%S")
        output_path = os.path.join(BACKUP_DIR, f"{conn['database']}_{ts}.sql")
    else:
        os.makedirs(os.path.dirname(os.path.abspath(output_path)), exist_ok=True)

    dump_bin = find_mysql_binary("mysqldump")
    use_docker = dump_bin is None

    env = os.environ.copy()
    if not use_docker and conn["password"]:
        env["MYSQL_PWD"] = conn["password"]

    def _execute_dump(use_single_tx: Optional[bool]) -> subprocess.CompletedProcess:
        cmd = build_mysqldump_cmd(
            conn,
            use_docker=use_docker,
            container_name=container_name,
            binary_path=dump_bin or "mysqldump",
            include_single_transaction=use_single_tx,
        )
        with open(output_path, "wb") as out_file:
            return subprocess.run(
                cmd, stdout=out_file, stderr=subprocess.PIPE, env=env, check=False
            )

    proc = _execute_dump(None)
    err_msg = proc.stderr.decode("utf-8", errors="replace").strip()

    # Fallback tự động nếu server/user không hỗ trợ SAVEPOINT của --single-transaction
    if proc.returncode != 0 and "SAVEPOINT sp does not exist" in err_msg:
        proc = _execute_dump(False)
        err_msg = proc.stderr.decode("utf-8", errors="replace").strip()

    if proc.returncode != 0:
        if os.path.exists(output_path) and os.path.getsize(output_path) == 0:
            os.remove(output_path)
        raise RuntimeError(f"Lỗi khi chạy mysqldump: {err_msg}")

    return os.path.abspath(output_path)


def restore_database(
    input_path: str,
    container_name: str = DEFAULT_CONTAINER,
) -> None:
    if not os.path.isfile(input_path):
        raise FileNotFoundError(f"Không tìm thấy file backup: {input_path}")

    conn = parse_mysql_url()
    mysql_bin = find_mysql_binary("mysql")
    use_docker = mysql_bin is None
    cmd = build_mysql_restore_cmd(
        conn,
        use_docker=use_docker,
        container_name=container_name,
        binary_path=mysql_bin or "mysql",
    )

    env = os.environ.copy()
    if not use_docker and conn["password"]:
        env["MYSQL_PWD"] = conn["password"]

    with open(input_path, "rb") as in_file:
        proc = subprocess.run(cmd, stdin=in_file, stderr=subprocess.PIPE, env=env, check=False)

    if proc.returncode != 0:
        err_msg = proc.stderr.decode("utf-8", errors="replace").strip()
        raise RuntimeError(f"Lỗi khi khôi phục database: {err_msg}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Sao lưu & Khôi phục MySQL 8 cho Personal OS")
    sub = parser.add_subparsers(dest="action", required=True)

    p_backup = sub.add_parser("backup", help="Xuất file .sql sao lưu database")
    p_backup.add_argument("--output", "-o", help="Đường dẫn file .sql đầu ra")
    p_backup.add_argument("--container", default=DEFAULT_CONTAINER, help="Tên container Docker MySQL")

    p_restore = sub.add_parser("restore", help="Khôi phục database từ file .sql")
    p_restore.add_argument("--input", "-i", required=True, help="Đường dẫn file .sql cần nạp")
    p_restore.add_argument("--container", default=DEFAULT_CONTAINER, help="Tên container Docker MySQL")

    args = parser.parse_args()
    if args.action == "backup":
        saved_file = backup_database(output_path=args.output, container_name=args.container)
        size_kb = os.path.getsize(saved_file) / 1024.0
        print(f"Sao lưu thành công ({size_kb:.1f} KB): {saved_file}")
    elif args.action == "restore":
        restore_database(input_path=args.input, container_name=args.container)
        print(f"Khôi phục thành công database từ file: {os.path.abspath(args.input)}")


if __name__ == "__main__":
    main()