#!/usr/bin/env bash
# Render 构建脚本：装依赖 + 收集静态文件（Whitenoise 需要）。
set -o errexit

pip install -r requirements.txt
python manage.py collectstatic --noinput
