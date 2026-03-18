# 图床工具

支持S3和WebDAV的CLI图床工具。

## 安装

```bash
pip install boto3 webdavclient3
python install.py
```

## 配置

```bash
image-bed config
```

### S3配置
- Bucket名称
- Region (如 us-east-1)
- Access Key ID / Secret Access Key
- 自定义Endpoint (可选，用于MinIO、腾讯COS、阿里OSS等)

### WebDAV配置
- WebDAV地址 (如 https://cloud.example.com/remote.php/dav/files/user/)
- 用户名 / 密码
- 上传目录 (默认 images)

## 使用

### 上传图片
```bash
image-bed upload photo.jpg
```

### 公开访问
```bash
image-bed upload photo.jpg --public
```

### 指定存储类型
```bash
image-bed upload photo.jpg -t webdav
image-bed upload photo.jpg -t s3
```

### 命令行参数
| 参数 | 说明 |
|------|------|
| -t, --type | 存储类型 (s3/webdav) |
| -p, --public | 公开访问 |
| -b, --bucket | S3 Bucket |
| -r, --region | S3 Region |
| -e, --endpoint | S3 Endpoint |
| --webdav-url | WebDAV地址 |
| --webdav-username | WebDAV用户名 |
| --webdav-password | WebDAV密码 |

配置文件: `~/.config/image-bed/config.json`
