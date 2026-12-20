# NetOps scripts

Wave 1 absorbed the useful ops scripts from `home-scripts` and `network-tools`.

| Path | Source | Purpose |
|------|--------|---------|
| `scripts/deploy/deploy.sh` | home-scripts | Multi-runtime deploy (`static` / `node` / `python` / `go`) |
| `scripts/deploy/serve.sh` | home-scripts | Local static server helper |
| `scripts/fonts/subset-tc-fonts.sh` | home-scripts | Traditional Chinese font subsetting |
| `scripts/fonts/subset-tc-fonts.py` | home-scripts | Python font subsetting |
| `scripts/vps/*.sh` | network-tools | VPS / client network ops |

Mutating scripts accept `--dry-run`. CI runs ShellCheck on every `*.sh` file in these directories.

```bash
./scripts/deploy/deploy.sh --mode node --port 3000 --dry-run
./scripts/deploy/serve.sh --port 8888 --dry-run
./scripts/fonts/subset-tc-fonts.sh --dry-run font.otf
./scripts/vps/hysteria2-vps-deploy.sh --dry-run
```
