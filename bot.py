import os, re, json, asyncio, threading, urllib.request
from itertools import permutations
from http.server import HTTPServer, BaseHTTPRequestHandler

BOT_TOKEN = "9108402190:AAHWtMSzqnfiXd7ZKBpWMdN-S74rVdCwQSw"
DATA_FILE = "ledger_pro_v2.json"

class KeepAlive(BaseHTTPRequestHandler):
    def do_GET(self): self.send_response(200); self.end_headers(); self.wfile.write(b"OK")
    def do_HEAD(self): self.send_response(200); self.end_headers()

def load_db():
    if not os.path.exists(DATA_FILE): return {}
    with open(DATA_FILE, "r", encoding="utf-8") as f: return json.load(f)

def save_db(db):
    with open(DATA_FILE, "w", encoding="utf-8") as f: json.dump(db, f, ensure_ascii=False)

def bcall(m, p):
    req = urllib.request.Request("https://api." + f"telegram.org/bot{BOT_TOKEN}/{m}", data=json.dumps(p).encode(), headers={"Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, timeout=10) as r: return json.loads(r.read().decode())
    except Exception as e: print("Err:", e, flush=True); return None


MM_DIGITS = str.maketrans("၀၁၂၃၄၅၆၇၈၉", "0123456789")

def normalize_text(t):
    t = t.translate(MM_DIGITS)
    t = re.sub(r'(?<![a-zA-Z])[oO](?=\d|bk|ထိပ်|ပိတ်|ဘရိတ်|ပတ်|ပါ|ထန|ထပ)', '0', t, flags=re.I)
    t = re.sub(r'(?<=\d)[oO](?![a-zA-Z])', '0', t, flags=re.I)
    return t

def rev_num(n): return n[1] + n[0]

def get_special_set(token):
    t = token.strip().lower()
    nk = ["07","70","18","81","24","42","35","53","69","96"]
    pw = ["05","50","16","61","27","72","38","83","49","94"]
    ap = [f"{i}{i}" for i in range(10)]
    if t in ("ပါနတ်ပူး", "ပါနက္ခတ်ပူး"): return list(dict.fromkeys(pw + nk + ap))
    if t in ("ပါပူး", "ပါဝါပူး"): return list(dict.fromkeys(pw + ap))
    if t in ("နတ်ပူး", "နက္ခတ်ပူး"): return list(dict.fromkeys(nk + ap))
    if t in ("0ပါပူး", "0ပူးပါ"): return [f"0{i}" for i in range(10)] + [f"{i}0" for i in range(10)]
    if t in ("n", "နက္ခတ်", "နက္ခ", "နတ်"): return nk
    if t in ("p", "ပါဝါ", "0p", "0ပါ"): return pw
    if t in ("s", "ဆယ်ပြည့်"): return ["00","19","91","28","82","37","73","46","64","55"]
    if t in ("t", "ညီကို", "ညီအစ်ကို"): return ["01","10","12","21","23","32","34","43","45","54","56","65","67","76","78","87","89","98","90","09"]
    if t in ("အပူး", "ပူး"): return ap
    if t == "စုံပူး": return ["00","22","44","66","88"]
    if t == "မပူး": return ["11","33","55","77","99"]
    if t in ("mm", "မမ"): return [f"{i}{j}" for i in "13579" for j in "13579"]
    if t in ("ss", "စုံစုံ"): return [f"{i}{j}" for i in "02468" for j in "02468"]
    if t in ("ms", "မစုံ", "မစ"): return [f"{i}{j}" for i in "13579" for j in "02468"]
    if t in ("sm", "စုံမ", "စမ"): return [f"{i}{j}" for i in "02468" for j in "13579"]
    return []


def expand_pattern(pat):
    pat = pat.strip()
    if not pat: return []
    m_kap = re.match(r'^(\d+)\s*/\s*(\d+)\s*ကပ်$', pat)
    if m_kap:
        return [f"{x}{y}" for x in m_kap.group(1) for y in m_kap.group(2)]
    m_khway = re.match(r'^(\d+)\s*(ခွေပူး|ခပ|ခွေ)$', pat)
    if m_khway:
        digs, kind = m_khway.group(1), m_khway.group(2)
        if kind == "ခွေ": return list(dict.fromkeys([f"{a}{b}" for a, b in permutations(digs, 2)]))
        u = list(dict.fromkeys(digs))
        return [f"{a}{b}" for a in u for b in u]
    m_tnpp = re.match(r'^(\d+)\s*ထိပ်နောက်ပိတ်ပူး$', pat)
    if m_tnpp:
        out = []
        for d in m_tnpp.group(1):
            out += [f"{d}{i}" for i in range(10)] + [f"{i}{j}" for i in range(10) for j in range(10) if (i+j)%10 == int(d)] + [f"{i}{d}" for i in range(10)]
        return list(dict.fromkeys(out + [f"{i}{i}" for i in range(10)]))
    m_tn = re.match(r'^(\d+)\s*(ထိပ်နောက်|ထန)$', pat)
    if m_tn:
        out = []
        for d in m_tn.group(1):
            out += [f"{d}{i}" for i in range(10)] + [f"{i}{j}" for i in range(10) for j in range(10) if (i+j)%10 == int(d)]
        return list(dict.fromkeys(out))
    m_tp = re.match(r'^(\d+)\s*(ထိပ်ပိတ်|ထပ)$', pat)
    if m_tp:
        out = []
        for d in m_tp.group(1):
            out += [f"{d}{i}" for i in range(10)] + [f"{i}{d}" for i in range(10)]
        return list(dict.fromkeys(out))
    m_pa = re.match(r'^(\d+)\s*(ပူးပါ|ပါ|ပတ်)$', pat)
    if m_pa:
        digs, kind = m_pa.group(1), m_pa.group(2)
        out = []
        for d in digs:
            if kind == "ပူးပါ": out += [f"{d}{i}" for i in range(10)] + [f"{i}{d}" for i in range(10)]
            else: out += [f"{d}{i}" for i in range(10) if str(i) != d] + [f"{i}{d}" for i in range(10) if str(i) != d] + [f"{d}{d}"]
        return list(dict.fromkeys(out))
    m_hb = re.match(r'^(\d+)\s*(ထိပ်|ပိတ်|ဘရိတ်|bk)$', pat, re.I)
    if m_hb:
        digs, kind = m_hb.group(1), m_hb.group(2).lower()
        out = []
        for d in digs:
            if kind == "ထိပ်": out += [f"{d}{i}" for i in range(10)]
            elif kind == "ပိတ်": out += [f"{i}{d}" for i in range(10)]
            else: out += [f"{i}{j}" for i in range(10) for j in range(10) if (i+j)%10 == int(d)]
        return list(dict.fromkeys(out))
    m_bk_pre = re.match(r'^(?:bk|ဘရိတ်)\s*(\d+)$', pat, re.I)
    if m_bk_pre:
        out = []
        for d in m_bk_pre.group(1):
            out += [f"{i}{j}" for i in range(10) for j in range(10) if (i+j)%10 == int(d)]
        return list(dict.fromkeys(out))
    sp_tokens = re.findall(r'(?:ပါနတ်ပူး|ပါနက္ခတ်ပူး|ပါပူး|ပါဝါပူး|နတ်ပူး|နက္ခတ်ပူး|0ပါပူး|0ပူးပါ|မမ|စုံစုံ|မစုံ|စုံမ|မစ|စမ|နက္ခတ်|နက္ခ|နတ်|ပါဝါ|0ပါ|0p|ဆယ်ပြည့်|ညီကို|ညီအစ်ကို|အပူး|စုံပူး|မပူး|ပူး|mm|ss|ms|sm|n|p|s|t)', pat, re.I)

    if sp_tokens and "".join(sp_tokens).lower() == re.sub(r'\s+', '', pat).lower():
        out = []
        for tk in sp_tokens: out += get_special_set(tk)
        return list(dict.fromkeys(out))
    if re.fullmatch(r'[\d\s\.,=/\-]+', pat):
        nums = re.findall(r'\d{2}', pat)
        if nums and len(re.sub(r'[\s\.,=/\-]', '', pat)) == len(nums) * 2: return nums
    return []

def num_traits(n):
    d1, d2 = int(n[0]), int(n[1])
    bk = (d1 + d2) % 10
    p1 = "စုံ" if d1 % 2 == 0 else "မ"
    p2 = "စုံ" if d2 % 2 == 0 else "မ"
    sp = []
    if n in ("07","70","18","81","24","42","35","53","69","96"): sp.append("နက္ခတ်")
    if n in ("05","50","16","61","27","72","38","83","49","94"): sp.append("ပါဝါ")
    if n in ("00","19","91","28","82","37","73","46","64","55"): sp.append("ဆယ်ပြည့်")
    if n in ("01","10","12","21","23","32","34","43","45","54","56","65","67","76","78","87","89","98","90","09"): sp.append("ညီကို")
    if d1 == d2: sp.append("အပူး")
    extra = f".{'.'.join(sp)}" if sp else ""
    return f"{bk}Bk.{bk}ဘရိတ်.{d1}ထိပ်.{d2}ပိတ်.{p1}{p2}{extra}"

def parse_ledger(raw_text, force_r=False):
    txt = normalize_text(raw_text)
    show_detail = bool(re.search(r'(ကွက်ပြ|စာရင်း|show)', txt, re.I))
    txt = re.sub(r'(ကွက်ပြ|စာရင်း|show|ဘင်ဂို|ဘင်|bin)', '', txt, flags=re.I).strip()
    txt = re.sub(r'(\d)\.\n(\d)', r'\1.\2', txt)
    lines = [l.strip() for l in txt.split('\n') if l.strip()]
    items, pending_pats, breakdown = {}, [], []

    for line in lines:
        line_clean = re.sub(r'(ကျပ်|ks)\s*$', '', line, flags=re.I).strip()
        m_split = re.match(r'^(.+?)\s+(\d+)\s*(?:r|အာ)\s*(\d+)$', line_clean, re.I)
        if m_split:
            pat_str, amt1, amt2 = m_split.group(1), int(m_split.group(2)), int(m_split.group(3))
            nums = expand_pattern(pat_str)
            if not nums: return None, None, f"❌ နားမလည်သောစာကြောင်း:\n`{line}`", show_detail
            for n in nums:
                items[n] = items.get(n, 0) + amt1
                r = rev_num(n)
                items[r] = items.get(r, 0) + amt2
                breakdown.append((line, {n: amt1, r: amt2}))
            continue

        m_price = re.match(r'^(.+?)(?:[\s=\.\-/]+|(r|အာ)\s*)(\d+)$', line_clean, re.I)
        if not m_price:
            m_price = re.match(r'^(\d+(?:ထိပ်နောက်ပိတ်ပူး|ထိပ်နောက်|ထန|ထိပ်ပိတ်|ထပ|ပူးပါ|ပါ|ပတ်|ထိပ်|ပိတ်|ဘရိတ်|bk|ခွေပူး|ခပ|ခွေ)|(?:bk|ဘရိတ်)\d+|\d+/\d+ကပ်|[a-zA-Z\u1000-\u109F]+)(r|အာ)?(\d+)$', line_clean, re.I)
        if m_price and not re.fullmatch(r'[\d\s\.,=/\-]+', line_clean):
            left, r_flag, amt = m_price.group(1).strip(), m_price.group(2), int(m_price.group(3))
            if re.search(r'(?:r|အာ)$', left, re.I):
                r_flag = "r"
                left = re.sub(r'(?:r|အာ)$', '', left, flags=re.I).strip()
            parts = re.findall(r'\d+\s*(?:ထိပ်နောက်ပိတ်ပူး|ထိပ်နောက်|ထန|ထိပ်ပိတ်|ထပ|ပူးပါ|ပါ|ပတ်|ထိပ်|ပိတ်|ဘရိတ်|bk|ခွေပူး|ခပ|ခွေ)|(?:bk|ဘရိတ်)\s*\d+|\d+/\d+\s*ကပ်|[^\s]+', left, re.I)
            nums = []
            if len(parts) > 1 and all(expand_pattern(p) for p in parts):
                for p in parts: nums += expand_pattern(p)
                nums = list(dict.fromkeys(nums))
            else:
                nums = expand_pattern(left)
            if not nums: return None, None, f"❌ နားမလည်သောစာကြောင်း:\n`{line}`", show_detail
            is_r = bool(r_flag) or force_r
            sub_map = {}
            for n in nums:
                items[n] = items.get(n, 0) + amt
                sub_map[n] = sub_map.get(n, 0) + amt
                if is_r and n[0] != n[1]:
                    r = rev_num(n)
                    items[r] = items.get(r, 0) + amt
                    sub_map[r] = sub_map.get(r, 0) + amt
            breakdown.append((line, sub_map))
            continue

        m_pure = re.match(r'^([\d\s\.,/\-]+?)(?:[=\s]+(\d+))?$', line_clean)
        if m_pure:
            g_part, amt_part = m_pure.group(1).strip(), m_pure.group(2)
            toks = re.findall(r'\d+', g_part)
            if amt_part and len(toks) >= 2 and all(len(x) == 2 for x in toks[:-1]):
                amt = int(amt_part)
                all_nums = pending_pats + toks[:-1]
                pending_pats = []
                sub_map = {}
                for n in all_nums:
                    items[n] = items.get(n, 0) + amt
                    sub_map[n] = sub_map.get(n, 0) + amt
                    if force_r and n[0] != n[1]:
                        r = rev_num(n)
                        items[r] = items.get(r, 0) + amt
                        sub_map[r] = sub_map.get(r, 0) + amt
                breakdown.append((line, sub_map))
                continue
            elif not amt_part and len(toks) >= 2 and all(len(x) == 2 for x in toks):
                amt = int(toks[-1])
                all_nums = pending_pats + toks[:-1]
                pending_pats = []
                sub_map = {}
                for n in all_nums:
                    items[n] = items.get(n, 0) + amt
                    sub_map[n] = sub_map.get(n, 0) + amt
                    if force_r and n[0] != n[1]:
                        r = rev_num(n)
                        items[r] = items.get(r, 0) + amt
                        sub_map[r] = sub_map.get(r, 0) + amt
                breakdown.append((line, sub_map))
                continue
            elif not amt_part and all(len(x) == 2 for x in toks):
                pending_pats.extend(toks)
                continue

        if expand_pattern(line_clean): return None, None, f"💰 ဈေးနှုန်းမပါ:\n`{line}`", show_detail
        return None, None, f"❌ နားမလည်သောစာကြောင်း:\n`{line}`", show_detail

    if pending_pats: return None, None, f"💰 ဈေးနှုန်းမပါ:\n`{' '.join(pending_pats)}`", show_detail
    return items, breakdown, None, show_detail

            is_r = bool(r_flag) or force_r
            sub_map = {}
            for n in nums:
                items[n] = items.get(n, 0) + amt
                sub_map[n] = sub_map.get(n, 0) + amt
                if is_r and n[0] != n[1]:
                    r = rev_num(n)
                    items[r] = items.get(r, 0) + amt
                    sub_map[r] = sub_map.get(r, 0) + amt
            breakdown.append((line, sub_map))
            continue

        m_pure = re.match(r'^([\d\s\.,/\-]+?)(?:[=\s]+(\d+))?$', line_clean)
        if m_pure:
            g_part, amt_part = m_pure.group(1).strip(), m_pure.group(2)
            toks = re.findall(r'\d+', g_part)
            if amt_part and len(toks) >= 2 and all(len(x) == 2 for x in toks[:-1]):
                amt = int(amt_part)
                all_nums = pending_pats + toks[:-1]; pending_pats = []
                sub_map = {}
                for n in all_nums:
                    items[n] = items.get(n, 0) + amt; sub_map[n] = sub_map.get(n, 0) + amt
                    if force_r and n[0] != n[1]:
                        r = rev_num(n); items[r] = items.get(r, 0) + amt; sub_map[r] = sub_map.get(r, 0) + amt
                breakdown.append((line, sub_map)); continue
            elif not amt_part and len(toks) >= 2 and all(len(x) == 2 for x in toks):
                amt = int(toks[-1])
                all_nums = pending_pats + toks[:-1]; pending_pats = []
                sub_map = {}
                for n in all_nums:
                    items[n] = items.get(n, 0) + amt; sub_map[n] = sub_map.get(n, 0) + amt
                    if force_r and n[0] != n[1]:
                        r = rev_num(n); items[r] = items.get(r, 0) + amt; sub_map[r] = sub_map.get(r, 0) + amt
                breakdown.append((line, sub_map)); continue
            elif not amt_part and all(len(x) == 2 for x in toks):
                pending_pats.extend(toks); continue

        if expand_pattern(line_clean): return None, None, f"💰 ဈေးနှုန်းမပါ:\n`{line}`", show_detail
        return None, None, f"❌ နားမလည်သောစာကြောင်း:\n`{line}`", show_detail

    if pending_pats: return None, None, f"💰 ဈေးနှုန်းမပါ:\n`{' '.join(pending_pats)}`", show_detail
    return items, breakdown, None, show_detail

            is_r = bool(r_flag) or force_r
            sub_map = {}
            for n in nums:
                items[n] = items.get(n, 0) + amt
                sub_map[n] = sub_map.get(n, 0) + amt
                if is_r and n[0] != n[1]:
                    r = rev_num(n)
                    items[r] = items.get(r, 0) + amt
                    sub_map[r] = sub_map.get(r, 0) + amt
            breakdown.append((line, sub_map))
            continue

        m_pure = re.match(r'^([\d\s\.,/\-]+?)(?:[=\s]+(\d+))?$', line_clean)
        if m_pure:
            g_part, amt_part = m_pure.group(1).strip(), m_pure.group(2)
            toks = re.findall(r'\d+', g_part)
            if amt_part and len(toks) >= 2 and all(len(x) == 2 for x in toks[:-1]):
                amt = int(amt_part)
                all_nums = pending_pats + toks[:-1]; pending_pats = []
                sub_map = {}
                for n in all_nums:
                    items[n] = items.get(n, 0) + amt; sub_map[n] = sub_map.get(n, 0) + amt
                    if force_r and n[0] != n[1]:
                        r = rev_num(n); items[r] = items.get(r, 0) + amt; sub_map[r] = sub_map.get(r, 0) + amt
                breakdown.append((line, sub_map)); continue
            elif not amt_part and len(toks) >= 2 and all(len(x) == 2 for x in toks):
                amt = int(toks[-1])
                all_nums = pending_pats + toks[:-1]; pending_pats = []
                sub_map = {}
                for n in all_nums:
                    items[n] = items.get(n, 0) + amt; sub_map[n] = sub_map.get(n, 0) + amt
                    if force_r and n[0] != n[1]:
                        r = rev_num(n); items[r] = items.get(r, 0) + amt; sub_map[r] = sub_map.get(r, 0) + amt
                breakdown.append((line, sub_map)); continue
            elif not amt_part and all(len(x) == 2 for x in toks):
                pending_pats.extend(toks); continue

        if expand_pattern(line_clean): return None, None, f"💰 ဈေးနှုန်းမပါ:\n`{line}`", show_detail
        return None, None, f"❌ နားမလည်သောစာကြောင်း:\n`{line}`", show_detail

    if pending_pats: return None, None, f"💰 ဈေးနှုန်းမပါ:\n`{' '.join(pending_pats)}`", show_detail
    return items, breakdown, None, show_detail

async def run_bot():
    offset = 0
    print("LEDGER PRO + P Check Started...", flush=True)
    while True:
        res = await asyncio.to_thread(bcall, "getUpdates", {"offset": offset, "timeout": 20})
        if res and res.get("ok"):
            for upd in res.get("result", []):
                offset = upd["update_id"] + 1
                msg = upd.get("message") or upd.get("channel_post")
                if not msg or "text" not in msg: continue
                cid, mid, txt = str(msg["chat"]["id"]), msg["message_id"], msg["text"].strip()
                db = load_db()
                cd = db.setdefault(cid, {"nums": {}, "slips": {}, "details": {}, "total": 0})
                cd.setdefault("details", {})

                if txt.startswith("/total"):
                    top = sorted(cd["nums"].items(), key=lambda x: x[1], reverse=True)[:15]
                    t_str = "\n".join([f"• `{k}` ➡️ {v:,}" for k, v in top]) or "မရှိသေးပါ"
                    await asyncio.to_thread(bcall, "sendMessage", {"chat_id": cid, "text": f"📊 **LEDGER PRO စာရင်းချုပ်**\n━━━━━━━━━━━━━━\n💰 စုစုပေါင်း Total: **{cd['total']:,}**\n🔢 အကွက်ရေ: **{len(cd['nums'])}** ကွက်\n\n🔥 **အများဆုံး အကွက်များ:**\n{t_str}", "parse_mode": "Markdown"})
                    continue

                if txt.startswith("/clear"):
                    db[cid] = {"nums": {}, "slips": {}, "details": {}, "total": 0}; save_db(db)
                    await asyncio.to_thread(bcall, "sendMessage", {"chat_id": cid, "text": "🗑️ စာရင်းအားလုံးကို 0 သို့ ရှင်းလင်းပြီးပါပြီ။"})
                    continue

                # ထွက်ဂဏန်း (P) စစ်ဆေးခြင်း (ဥပမာ- 52 သို့မဟုတ် /p 52)
                m_win = re.match(r'^(?:/p\s+|p\s*)?(\d{2})$', normalize_text(txt), re.I)
                if m_win:
                    w = m_win.group(1)
                    win_amt = cd["nums"].get(w, 0)
                    hits = []
                    for sid, bd_list in cd["details"].items():
                        for raw_l, smap in bd_list:
                            if w in smap: hits.append(f"• `{raw_l}` ➡️ **{smap[w]:,}**")
                    hit_str = "\n".join(hits) if hits else "မိထားသော စာရင်းမရှိပါ"
                    await asyncio.to_thread(bcall, "sendMessage", {"chat_id": cid, "reply_to_message_id": mid, "text": f"🎯 **ထွက်ဂဏန်း: {w}**\n({num_traits(w)})\n━━━━━━━━━━━━━━\n🏆 စုစုပေါင်း P ပေါက်ငွေ: **{win_amt:,}**\n💰 စာရင်းချုပ် Total: **{cd['total']:,}**\n\n📋 **မိထားသော စာရင်းများ:**\n{hit_str}", "parse_mode": "Markdown"})
                    continue

                if re.fullmatch(r'cc', txt, re.I) and "reply_to_message" in msg:
                    oid = str(msg["reply_to_message"]["message_id"])
                    if oid in cd["slips"]:
                        old = cd["slips"].pop(oid); cd["details"].pop(oid, None)
                        sub = sum(old.values())
                        for k, v in old.items():
                            cd["nums"][k] = max(0, cd["nums"].get(k, 0) - v)
                            if cd["nums"][k] == 0: del cd["nums"][k]
                        cd["total"] = max(0, cd["total"] - sub); save_db(db)
                        await asyncio.to_thread(bcall, "sendMessage", {"chat_id": cid, "reply_to_message_id": mid, "text": f"🗑️ ဖျက်ပြီး (-{sub:,})\n💰 လက်ကျန် Total: **{cd['total']:,}**", "parse_mode": "Markdown"})
                    continue

                if re.fullmatch(r'(?:r|အာ)', txt, re.I) and "reply_to_message" in msg:
                    orig_txt = msg["reply_to_message"].get("text", "")
                    parsed, bd, err, show_d = parse_ledger(orig_txt, force_r=True)
                    if parsed:
                        s_sum = sum(parsed.values())
                        for k, v in parsed.items(): cd["nums"][k] = cd["nums"].get(k, 0) + v
                        cd["slips"][str(mid)] = parsed; cd["details"][str(mid)] = bd; cd["total"] += s_sum; save_db(db)
                        det = "\n" + " ".join([f"`{k}`={v}" for k, v in parsed.items()]) if show_d else ""
                        await asyncio.to_thread(bcall, "sendMessage", {"chat_id": cid, "reply_to_message_id": mid, "text": f"🔁 **R ပြောင်းတွက်ပြီး:** {s_sum:,} ({len(parsed)} ကွက်){det}\n💰 စုစုပေါင်း Total: **{cd['total']:,}**", "parse_mode": "Markdown"})
                    continue

                parsed, bd, err, show_d = parse_ledger(txt)
                if err:
                    await asyncio.to_thread(bcall, "sendMessage", {"chat_id": cid, "reply_to_message_id": mid, "text": err, "parse_mode": "Markdown"})
                elif parsed:
                    s_sum = sum(parsed.values())
                    for k, v in parsed.items(): cd["nums"][k] = cd["nums"].get(k, 0) + v
                    cd["slips"][str(mid)] = parsed; cd["details"][str(mid)] = bd; cd["total"] += s_sum; save_db(db)
                    det = "\n" + " ".join([f"`{k}`={v}" for k, v in parsed.items()]) if show_d else ""
                    await asyncio.to_thread(bcall, "sendMessage", {"chat_id": cid, "reply_to_message_id": mid, "text": f"✅ ကျသင့်ငွေ: **{s_sum:,}** ({len(parsed)} ကွက်){det}\n💰 စုစုပေါင်း Total: **{cd['total']:,}**", "parse_mode": "Markdown"})
        await asyncio.sleep(0.3)

if __name__ == "__main__":
    threading.Thread(target=lambda: HTTPServer(("0.0.0.0", int(os.environ.get("PORT", 10000))), KeepAlive).serve_forever(), daemon=True).start()
    asyncio.run(run_bot())
