#!/usr/bin/env python3
"""图床工具 - 支持S3和WebDAV上传"""

import argparse
import os
import sys
import json
from pathlib import Path
import time

try:
    import boto3
    from botocore.exceptions import ClientError, NoCredentialsError
except ImportError:
    boto3 = None

try:
    import webdavclient3 as webdav
except ImportError:
    webdav = None


CONFIG_FILE = Path.home() / ".config" / "image-bed" / "config.json"


def load_config():
    """加载配置"""
    if not CONFIG_FILE.exists():
        return {}
    with open(CONFIG_FILE, "r") as f:
        return json.load(f)


def save_config(config):
    """保存配置"""
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    with open(CONFIG_FILE, "w") as f:
        json.dump(config, f, indent=2)
    print(f"配置已保存到 {CONFIG_FILE}")


def configure():
    """交互式配置"""
    print("=== 图床配置 ===\n")
    print("支持的存储类型:")
    print("  1. S3 (Amazon S3, MinIO, 腾讯COS, 阿里OSS等)")
    print("  2. WebDAV (NextCloud, ownCloud, 群晖等)\n")

    storage_type = input("请选择存储类型 (1/2) [1]: ").strip() or "1"

    config = {"type": "s3" if storage_type == "1" else "webdav"}

    if config["type"] == "s3":
        config["bucket"] = input("请输入Bucket名称: ").strip()
        config["region"] = input("请输入Region (如 us-east-1): ").strip()
        config["access_key_id"] = input("请输入Access Key ID: ").strip()
        config["secret_access_key"] = input("请输入Secret Access Key: ").strip()
        endpoint = input("请输入自定义Endpoint URL (可选，直接回车跳过): ").strip()
        if endpoint:
            config["endpoint_url"] = endpoint
        public = input("是否默认公开访问? (y/N): ").strip().lower()
        config["public_default"] = public == "y"
    else:
        config["webdav_url"] = input("请输入WebDAV地址 (如 https://example.com/remote.php/dav/files/user/): ").strip()
        config["webdav_username"] = input("请输入WebDAV用户名: ").strip()
        config["webdav_password"] = input("请输入WebDAV密码: ").strip()
        config["webdav_path"] = input("请输入上传目录 (如 images/): ").strip() or "images"
        public = input("是否默认公开访问? (y/N): ").strip().lower()
        config["public_default"] = public == "y"

    save_config(config)
    print("\n配置完成!")


def upload_s3(file_path, config=None, **kwargs):
    """上传到S3"""
    if boto3 is None:
        print("错误: 请先安装boto3 (pip install boto3)")
        sys.exit(1)

    bucket = kwargs.get("bucket") or config.get("bucket")
    region = kwargs.get("region") or config.get("region")
    access_key = kwargs.get("access_key") or config.get("access_key_id")
    secret_key = kwargs.get("secret_key") or config.get("secret_access_key")
    endpoint = kwargs.get("endpoint") or config.get("endpoint_url")
    public = kwargs.get("public", config.get("public_default", False))

    if not all([bucket, region, access_key, secret_key]):
        print("错误: S3配置不完整")
        sys.exit(1)

    file_path = os.path.abspath(file_path)
    if not os.path.exists(file_path):
        print(f"错误: 文件不存在: {file_path}")
        sys.exit(1)

    file_name = os.path.basename(file_path)
    object_name = f"images/{int(time.time() * 1000)}_{file_name}"

    try:
        client_kwargs = {
            "aws_access_key_id": access_key,
            "aws_secret_access_key": secret_key,
            "region_name": region
        }
        if endpoint:
            client_kwargs["endpoint_url"] = endpoint

        s3_client = boto3.client("s3", **client_kwargs)

        extra_args = {}
        if public:
            extra_args["ACL"] = "public-read"

        s3_client.upload_file(file_path, bucket, object_name, ExtraArgs=extra_args)

        if endpoint:
            url = f"{endpoint.rstrip('/')}/{bucket}/{object_name}"
        else:
            url = f"https://{bucket}.s3.{region}.amazonaws.com/{object_name}"

        if not public:
            try:
                url = s3_client.generate_presigned_url(
                    "get_object",
                    Params={"Bucket": bucket, "Key": object_name},
                    ExpiresIn=604800
                )
            except:
                pass

        print(url)
        return url

    except NoCredentialsError:
        print("错误: AWS凭证无效")
        sys.exit(1)
    except ClientError as e:
        print(f"错误: 上传失败 - {e}")
        sys.exit(1)


def upload_webdav(file_path, config=None, **kwargs):
    """上传到WebDAV"""
    if webdav is None:
        print("错误: 请先安装webdavclient3 (pip install webdavclient3)")
        sys.exit(1)

    webdav_url = kwargs.get("webdav_url") or config.get("webdav_url")
    username = kwargs.get("webdav_username") or config.get("webdav_username")
    password = kwargs.get("webdav_password") or config.get("webdav_password")
    upload_path = kwargs.get("webdav_path") or config.get("webdav_path") or "images"
    public = kwargs.get("public", config.get("public_default", False))

    if not all([webdav_url, username, password]):
        print("错误: WebDAV配置不完整")
        sys.exit(1)

    file_path = os.path.abspath(file_path)
    if not os.path.exists(file_path):
        print(f"错误: 文件不存在: {file_path}")
        sys.exit(1)

    file_name = os.path.basename(file_path)
    remote_path = f"{upload_path.rstrip('/')}/{int(time.time() * 1000)}_{file_name}"

    try:
        client = webdav.Client({
            "webdav_hostname": webdav_url,
            "webdav_login": username,
            "webdav_password": password
        })

        # 确保目录存在
        path_parts = remote_path.split("/")
        for i in range(1, len(path_parts)):
            partial_path = "/".join(path_parts[:i])
            if not client.check(partial_path):
                client.mkdir(partial_path)

        # 上传文件
        client.upload_sync(
            remote_path=remote_path,
            local_path=file_path
        )

        # 生成URL
        # WebDAV服务器通常需要认证，无法直接生成公开链接
        # 尝试从webdav_url推断可能的公开访问地址
        url = remote_path

        if public:
            # 尝试常见推断方式
            base_url = webdav_url.replace("/remote.php/dav/files/" + username, "")
            if webdav_url != base_url:  # 替换成功
                url = f"{base_url}/s/{remote_path}"
            else:
                url = f"{webdav_url.rstrip('/')}/{remote_path}"

        print(url)
        return url

    except Exception as e:
        print(f"错误: WebDAV上传失败 - {e}")
        sys.exit(1)


def upload(file_path, **kwargs):
    """根据配置类型选择上传方式"""
    config = load_config()
    storage_type = kwargs.pop("type", None) or config.get("type", "s3")

    if storage_type == "webdav":
        upload_webdav(file_path, config, **kwargs)
    else:
        upload_s3(file_path, config, **kwargs)


def main():
    parser = argparse.ArgumentParser(
        description="图床工具 - 上传图片到S3或WebDAV",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
示例:
  image-bed config                          # 配置存储信息
  image-bed upload photo.jpg               # 上传图片
  image-bed upload photo.jpg --public       # 公开访问
  image-bed upload photo.jpg -t webdav     # 指定使用WebDAV
        """
    )

    subparsers = parser.add_subparsers(dest="command", help="可用命令")

    # config命令
    subparsers.add_parser("config", help="配置存储信息")

    # upload命令
    upload_parser = subparsers.add_parser("upload", help="上传图片")
    upload_parser.add_argument("file", help="要上传的图片文件路径")
    upload_parser.add_argument("--type", "-t", choices=["s3", "webdav"], help="指定存储类型")
    upload_parser.add_argument("--public", "-p", action="store_true", help="公开访问")
    upload_parser.add_argument("--bucket", help="S3 Bucket名称")
    upload_parser.add_argument("--region", "-r", help="S3 Region")
    upload_parser.add_argument("--access-key", help="Access Key ID")
    upload_parser.add_argument("--secret-key", help="Secret Access Key")
    upload_parser.add_argument("--endpoint", "-e", help="S3自定义Endpoint")
    upload_parser.add_argument("--webdav-url", help="WebDAV地址")
    upload_parser.add_argument("--webdav-username", help="WebDAV用户名")
    upload_parser.add_argument("--webdav-password", help="WebDAV密码")
    upload_parser.add_argument("--webdav-path", help="WebDAV上传目录")

    args = parser.parse_args()

    if args.command == "config":
        configure()
    elif args.command == "upload":
        upload(
            args.file,
            type=args.type,
            public=args.public,
            bucket=args.bucket,
            region=args.region,
            access_key=args.access_key,
            secret_key=args.secret_key,
            endpoint=args.endpoint,
            webdav_url=args.webdav_url,
            webdav_username=args.webdav_username,
            webdav_password=args.webdav_password,
            webdav_path=args.webdav_path
        )
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
