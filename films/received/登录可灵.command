#!/bin/zsh
# Start a fresh official OAuth session when the artist is at the computer.
set -eu
cd -- "${0:A:h}"
if ! command -v npx >/dev/null; then
    print '请在装有 Node.js 的终端中运行此文件。'
    exit 1
fi
client=(npx --yes --registry=https://registry.npmjs.org --package=@klingai/cli-cn@0.5.3 kling)
if login_status=$("${client[@]}" who_am_i 2>&1); then
    print '可灵国内站已连接，可以回到对话继续。'
    exit 0
fi
if [[ "$login_status" != *尚无登录态* ]]; then
    print '暂时无法核对登录状态，请回到对话排查连接。'
    exit 1
fi
print '请在浏览器里完成可灵国内站登录。此操作仅用于登录。'
"${client[@]}" login
print '授权完成。请回到对话，告知已登录。'
