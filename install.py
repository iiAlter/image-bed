#!/usr/bin/env python3
"""安装脚本"""

import os
import sys
import shutil

try:
    from pathlib import Path
except ImportError:
    from pathlib2 import Path

def get_install_path():
    """获取安装路径"""
    if os.name == "nt":  # Windows
        install_dir = Path(os.environ.get("LOCALAPPDATA", Path.home() / "AppData" / "Local")) / "s3-image-bed"
    else:  # Unix/Linux/Mac
        install_dir = Path.home() / ".local" / "bin"

    return install_dir

def install():
    source = Path(__file__).parent / "image-bed.py"
    install_dir = get_install_path()
    install_dir.mkdir(parents=True, exist_ok=True)

    target = install_dir / "image-bed"

    # 复制文件
    shutil.copy2(source, target)

    # 设置执行权限
    os.chmod(target, 0o755)

    print(f"安装完成!")
    print(f"安装路径: {target}")

    if os.name != "nt":
        # Unix系统尝试添加到PATH
        shell_rc = Path.home() / ".bashrc"
        if not (Path.home() / ".zshrc").exists() else Path.home() / ".zshrc"

        path_line = f'\nexport PATH="{install_dir}:$PATH"\n'

        if not shell_rc.exists() or path_line not in shell_rc.read_text():
            with open(shell_rc, "a") as f:
                f.write(f"\n# s3-image-bed\n{path_line}")
            print(f"已添加 {install_dir} 到 PATH")
            print(f"请运行: source ~/{shell_rc.name}")

def uninstall():
    target = get_install_path() / "s3-image-bed"
    if target.exists():
        target.unlink()
        print(f"已卸载: {target}")
    else:
        print(f"未找到安装文件: {target}")

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "uninstall":
        uninstall()
    else:
        install()
