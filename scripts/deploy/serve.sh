#!/usr/bin/env bash
# =============================================
# 本地轻量静态服务启动脚本
# 默认服务当前目录；可用 --dir / --file / --port 参数化
# =============================================
set -euo pipefail

PORT="${PORT:-8888}"
SERVE_DIR="${SERVE_DIR:-.}"
HTML_FILE=""
DRY_RUN="false"

usage() {
  cat <<'EOF'
用法: serve.sh [选项]

选项:
  --dir DIR        静态目录（默认: 当前目录）
  --file FILE      若指定，根路径返回该 HTML 文件
  --port PORT      监听端口（默认: 8888）
  --dry-run        仅预览将启动的服务，不实际监听
  --help           显示帮助
EOF
}

while [[ $# -gt 0 ]]; do
  case "$1" in
    --help|-h) usage; exit 0 ;;
    --dir) SERVE_DIR="$2"; shift 2 ;;
    --file) HTML_FILE="$2"; shift 2 ;;
    --port) PORT="$2"; shift 2 ;;
    --dry-run) DRY_RUN="true"; shift ;;
    *) echo "未知参数: $1"; usage; exit 1 ;;
  esac
done

if ! [[ "$PORT" =~ ^[0-9]+$ ]] || [ "$PORT" -lt 1 ] || [ "$PORT" -gt 65535 ]; then
  echo "❌ 无效端口: $PORT"
  exit 1
fi

if [[ ! -d "$SERVE_DIR" ]]; then
  echo "❌ 找不到目录 $SERVE_DIR"
  exit 1
fi

if [[ -n "$HTML_FILE" && ! -f "$HTML_FILE" ]]; then
  echo "❌ 找不到 $HTML_FILE"
  exit 1
fi

get_ip() {
  ifconfig 2>/dev/null \
    | grep "inet " \
    | grep -v "127.0.0.1" \
    | grep -v "198." \
    | awk '{print $2}' \
    | head -1
}

IP=$(get_ip 2>/dev/null || echo "localhost")
URL="http://${IP}:${PORT}"

if command -v python3 &>/dev/null; then
  SERVER="python"
elif command -v bun &>/dev/null; then
  SERVER="bun"
elif command -v node &>/dev/null; then
  SERVER="node"
else
  echo "❌ 需要 Python3 / Node.js / Bun 其中至少一个"
  exit 1
fi

echo "本地静态服务"
echo "   目录: $SERVE_DIR"
echo "   访问: $URL"
echo "   运行时: $SERVER"

if [ "$DRY_RUN" = "true" ]; then
  echo "dry-run: 不会启动服务器"
  exit 0
fi

cd "$SERVE_DIR"

case "$SERVER" in
  python)
    exec python3 -m http.server "$PORT" --bind 0.0.0.0
    ;;
  bun)
    BUN_SCRIPT=$(mktemp /tmp/netops-serve-XXXX.js)
    cat > "$BUN_SCRIPT" << BUNEOF
const dir = "$PWD";
Bun.serve({
  port: $PORT,
  async fetch(req) {
    const url = new URL(req.url);
    const path = url.pathname === "/" ? "/index.html" : url.pathname;
    const file = Bun.file(dir + path);
    if (await file.exists()) {
      return new Response(file);
    }
    return new Response("Not Found", { status: 404 });
  }
});
console.log("bun server on :$PORT");
BUNEOF
    exec bun run "$BUN_SCRIPT"
    ;;
  node)
    exec node -e "
const http=require('http'),fs=require('fs'),path=require('path');
const root=process.cwd();
http.createServer((req,res)=>{
  const rel=req.url==='/'?'/index.html':req.url;
  const fp=path.join(root, path.normalize(rel).replace(/^\\.\\./,''));
  fs.readFile(fp,(err,data)=>{
    if(err){res.writeHead(404);res.end('Not Found');return;}
    res.writeHead(200);res.end(data);
  });
}).listen($PORT,'0.0.0.0',()=>console.log('node server on :$PORT'));
"
    ;;
esac
