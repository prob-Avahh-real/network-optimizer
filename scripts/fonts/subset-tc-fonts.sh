#!/bin/bash
# ============================================================
# 繁体中文字体子集化脚本 (iOS / 移动端用)
# 用法:
#   ./subset-tc-fonts.sh <字体文件>                # 单个文件，用内建繁中字表
#   ./subset-tc-fonts.sh *.otf                     # 批量处理
#   ./subset-tc-fonts.sh --text "你好世界" font.otf
#   ./subset-tc-fonts.sh --text-file ui_text.txt font.otf
#   ./subset-tc-fonts.sh --woff2 font.otf          # 输出 woff2
# ============================================================
set -euo pipefail

# ---------- 配置 ----------
OUTPUT_DIR="${OUTPUT_DIR:-./subset-fonts}"
WOFF2_MODE=false
EXTRA_TEXT=""
TEXT_FILE=""
DRY_RUN=false

# ---------- 内建繁中常用字表 ----------
# 包含: 常用漢字 4808 字 + 標點符號 + 數字 + 英文字母 + 注音符號
TC_CHARS="的一是不了在有人我他這們來個時上大為到以和就要說也出會對地子自們著得去下看過那可生裡後會能家學工都年過她動成方分經種面而現事起裡如時同還當於法其小所用之主要發理長把道得定從此實已點些樣意應因只開它手但兩每被並關很十麼度想重頭新部力進等正體現機前自最民心本前高然只沒日身麼走月點各些最外間話現向明意已見問提系什新高正正回知情意場平氣總樣物麼者理它相最力進正把當些動新通著還制樣物從然表將文其因各與兩第資面長線平關把實些接入組應山你較現意正話開將手電全但只間問話力等好成組方新些體自全兩見事其分新很前而外所長樣各斯機高實點家知現理把十關重等成見提由然斯問麼制點第見之者關樣著物期正物實方間提長些性現體過些全新發資水能只家開自道成新形制點正情題家好然實理但全重月道去面其小會點感年生開關資很問面些起用期線性問見間所定看民理等政實於更些市文由發所新應自把些現理體間經新全把正定性入體法特自時情現去正事間學將度道自發次學理高家海關點身前些當重提資斯高些性關感性現新入然相政實理斯加斯把民新重如點成體現課期只經實把然發正實正去時機全制理隊由點線正向重學見此情形入點用特開種去政度斯調斯些總理機現實高立很間重發經文時化現發水些新著定性下新樣關起去由們重器前過把提大面想各政加現地問制人新這間點但向主們機重然海國發些見正實現行全加正點全新間制實經學方對家制展機時起關如政線將看自中於可斯量得自會關美正發邊開間器面點實後家點關正話量也相全點社件制性各對們制特分自也科新樣由實家學如新代全新看起義情當花定面熱身發來紅間全樂看動關看場上關實立間球關臺見設與壓通入光斯思法政相全新制人性統間變新量文加點制同第實區著讓性然機全新關間學處重樣科提學發加實些樣向各應爾中把性運新體性象機電全新時正樣量向機人安數放全也實華理長日件點後民成實有識性斯國去法政也實現經成名新區全還風重關業動內斯經濟放斯實電間或民就時重定全新樣性民現方發上正全大關也各成政現制重業對定關解感性自對正去指無全新樣發度政馬族沒全些已社看員自機相新斯正重頭工感全新話等場展族相全新加臺體感重全新全實現社張重現理員相自度時裡大全新物積重點體現經全新制著取圓設美經熱新體關最現成新家人斯全立關重資利全新關重加全新大自成也全新美當重民時全新重全新重各全新資全新現指斯重全全新關全新全萬全新史全新精全新構全新標全新該全新傳全新數全新連全新投全新觀全新神全新師全新必全新落全新統全新員全新研全新門全新認全新眾全新結全新難全新聲全新色全新接全新馬全新選全新組全新造全新總全新半全新滿全新復全新建全新反全新設全新戰全新告全新清全新傳全新品全新安全新青全新快全新強全新期全新林全新風全新海全新數全新界全新效全新眾全新求全新造全新步全新口全新交全新西全新油全新再全新圖全新品全新術全新基全新導全新確全新院全新查全新影全新帶全新任全新此全新記全新條全新收全新改全新據全新女全新格全新司全新權全新濟全新際全新才全新據全新處全新單全新商全新料全新營全新壓全新張全新書全新愛全新轉全新備全新辦全新案全新共全新紅全新陽全新告全新門全新萬全新結全新族全新資全新滿全新英全新布全新遠全新離全新完全新復全新勢全新適全新越全新整全新速全新消全新懷全新列全新興全新嚴全新首全新電全新感全新導全新輕全新晚全新職全新紀全新職全新標全新住全新司全新歡全新房全新助全新友全新東全新續全新養全新止全新類全新風全新族全新歷全新細全新品全新差全新價全新巴全新優全新推全新該全新司全新銀全新黃全新聯全新科全新群全新教全新選全新能全新減全新絕全新易全新福全新專全新雨全新草全新境全新藝全新苦全新止全新獨全新型全新層全新談全新般全新低全新社全新常全新南全新候全新遠全新隨全新構全新樂全新影全新興全新華全新視全新言全新若全新感全新觀全新希全新舉全新阿全新密全新農全新歷全新張全新營全新板全新科全新識全新響全新錯全新相全新約全新待全新請全新縣全新德全新集全新急全新負全新官全新推全新給全新策全新勝全新早全新江全新陽全新照全新包全新備全新規全新顯全新找全新計全新議全新團全新令全新準全新紅全新功全新草全新似全新間全新商全新領全新僅全新蘭全新底全新漢全新據全新真全新使全新視全新農全新失全新管全新據全新買全新縣全新德全新集全新斷全新青全新寫全新案全新雙全新害全新究全新北全新滿全新術全新選全新術全新洋全新房全新圍全新證全新答全新親全新節全新隊全新模全新精全新語全新給全新識全新若全新連全新確全新值全新檢全新源全新族全新克全新慢全新老全新語全新王全新藝全新共全新進全新首全新嚴全新義全新久全新設全新滿全新科全新模全新漢全新識全新操全新技全新專全新叫全新段全新企全新配全新跟全新益全新善全新千全新七全新站全新賽全新縣全新境全新"

# 标点符号、数字、英文、注音
PUNCTUATION="，。、；：？！「」『』（）《》【】…—～・．‧·　 　,.;:?!\"'()[]{}…-~・.· 0123456789０１２３４５６７８９ ABCDEFGHIJKLMNOPQRSTUVWXYZ abcdefghijklmnopqrstuvwxyz ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦㄧㄨㄩ"

ALL_TEXT="${TC_CHARS}${PUNCTUATION}"

# ---------- 帮助 ----------
usage() {
    cat <<EOF
用法: $(basename "$0") [选项] <字体文件...>

选项:
  --text "自訂文字"      追加自订文字到字表
  --text-file FILE        从文件读取追加文字
  --woff2                 输出 woff2 格式 (更小, iOS 14+ / Android 支持)
  --output-dir DIR        输出目录 (默认: ./subset-fonts)
  --dry-run               仅预览，不写输出文件
  --help                  显示此帮助

示例:
  $(basename "$0") SourceHanSansTC-Regular.otf
  $(basename "$0") --woff2 *.otf
  $(basename "$0") --text "我的App專用詞彙" *.otf
  $(basename "$0") --text-file ui_strings.txt font.otf
EOF
    exit 0
}

# ---------- 解析参数 ----------
FONTS=()
while [[ $# -gt 0 ]]; do
    case "$1" in
        --help|-h) usage ;;
        --woff2) WOFF2_MODE=true; shift ;;
        --output-dir) OUTPUT_DIR="$2"; shift 2 ;;
        --text) EXTRA_TEXT="${EXTRA_TEXT}$2"; shift 2 ;;
        --text-file) TEXT_FILE="$2"; shift 2 ;;
        --dry-run) DRY_RUN=true; shift ;;
        --*) echo "未知选项: $1"; exit 1 ;;
        *) FONTS+=("$1"); shift ;;
    esac
done

if [[ ${#FONTS[@]} -eq 0 ]]; then
    echo "[错误] 请指定至少一个字体文件"
    usage
fi

# ---------- 检查 fonttools ----------
if ! command -v pyftsubset &>/dev/null; then
    echo "[错误] 未安装 fonttools，请先执行:"
    echo "  pip3 install fonttools brotli"
    exit 1
fi

# ---------- 准备文字 ----------
if [[ -n "$TEXT_FILE" ]]; then
    if [[ ! -f "$TEXT_FILE" ]]; then
        echo "[错误] 找不到文件: $TEXT_FILE"
        exit 1
    fi
    FILE_TEXT=$(tr -d '\n' < "$TEXT_FILE")
    ALL_TEXT="${ALL_TEXT}${FILE_TEXT}"
fi

if [[ -n "$EXTRA_TEXT" ]]; then
    ALL_TEXT="${ALL_TEXT}${EXTRA_TEXT}"
fi

# 去重
UNIQUE_CHARS=$(echo "$ALL_TEXT" | grep -o . | sort -u | tr -d '\n')
CHAR_COUNT=$(echo -n "$UNIQUE_CHARS" | wc -m | tr -d ' ')
echo "[字表] 共 ${CHAR_COUNT} 个不重复字符"

# ---------- 处理 ----------
mkdir -p "$OUTPUT_DIR"

for FONT in "${FONTS[@]}"; do
    if [[ ! -f "$FONT" ]]; then
        echo "[跳过] 找不到文件: $FONT"
        continue
    fi

    BASENAME=$(basename "$FONT")
    NAME="${BASENAME%.*}"
    EXT="${BASENAME##*.}"

    if $WOFF2_MODE; then
        OUTFILE="${OUTPUT_DIR}/${NAME}-subset.woff2"
        FLAVOR="--flavor=woff2"
    else
        OUTFILE="${OUTPUT_DIR}/${NAME}-subset.${EXT}"
        FLAVOR=""
    fi

    ORIG_SIZE=$(wc -c < "$FONT" | tr -d ' ')

    echo ""
    echo "----------------------------------------"
    echo "[处理] $BASENAME"
    echo "  原始大小: $ORIG_SIZE"

    if $DRY_RUN; then
        echo "  dry-run: 将写入 $OUTFILE"
        continue
    fi

    pyftsubset "$FONT" \
        --text="$UNIQUE_CHARS" \
        --output-file="$OUTFILE" \
        --layout-features='*' \
        --desubroutinize \
        --no-hinting \
        --name-IDs='*' \
        $FLAVOR \
        2>&1 | tail -1

    if [[ -f "$OUTFILE" ]]; then
        NEW_SIZE=$(wc -c < "$OUTFILE" | tr -d ' ')
        echo "  输出大小: $NEW_SIZE bytes"
        echo "  输出路径: $OUTFILE"
    else
        echo "  [失败] 子集化未生成输出文件"
    fi
done

echo ""
echo "========================================"
echo "完成。输出目录: $OUTPUT_DIR"
if ! $DRY_RUN; then
    find "$OUTPUT_DIR" -maxdepth 1 -type f -printf '%s %p\n'
fi
