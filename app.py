# -*- coding: utf-8 -*-
import os
import json
import re
import urllib.request
import urllib.parse
import streamlit as st

API_KEY = os.getenv("ZHIPU_API_KEY")
BASE_URL = "https://open.bigmodel.cn/api/paas/v4/chat/completions"
DATA_FILE = "gushi_cache.json"

def parse_mark_text(text):
    """按标记分割文本，替代JSON解析，彻底避开JSON报错"""
    result = {
        "原文": "",
        "重点字词": "",
        "译文": "",
        "中心主旨": "",
        "必考名句": "",
        "简答考题": ""
    }
    for key in result.keys():
        pattern = rf"==={key}===(.*?)(?===|$)"
        match = re.search(pattern, text, re.S)
        if match:
            result[key] = match.group(1).strip()
    return result

def load_cache():
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            return {}
    return {}

def save_cache(cache_data):
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(cache_data, f, ensure_ascii=False, indent=2)

cache = load_cache()

def get_poem_analysis(title):
    if not API_KEY:
        return {"error": True, "msg": "未配置 ZHIPU_API_KEY 环境变量"}

    prompt = f"""你是初中语文老师，解析古诗文《{title}》。
全部输出中文，禁止英文！
严格使用下面标记输出，不要JSON，不要markdown，不要多余文字。
===原文===
输出完整古诗/文言文
===重点字词===
列出重点词语+中文释义
===译文===
完整白话文翻译
===中心主旨===
诗歌思想情感主旨
===必考名句===
默写考试常考句子
===简答考题===
2道中文简答题，附带参考答案
"""
    payload = {
        "model": "glm-4-flash",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1
    }
    req_body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        BASE_URL,
        data=req_body,
        headers={
            "Authorization": f"Bearer {API_KEY}",
            "Content-Type": "application/json"
        }
    )
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            res_data = json.loads(resp.read().decode("utf-8"))
            content = res_data["choices"][0]["message"]["content"]
            item = parse_mark_text(content)
            item["error"] = False
            return item
    except Exception as e:
        return {"error": True, "msg": f"调用失败：{str(e)}"}

# ----------------页面渲染----------------
st.set_page_config(page_title="古诗文背诵助手", layout="wide")
st.title("📚 古诗文背诵助手")
st.markdown("---")

# ========== 1 查询解析模块 ==========
st.header("🔍 查询解析")
col_left, col_right = st.columns([0.32, 0.68])
with col_left:
    input_title = st.text_input("输入古诗文名称", placeholder="例如：桃花源记、蒹葭")
    btn_query = st.button("🔍 查询", use_container_width=True)
    btn_show_list = st.button("📋查看全部已缓存篇目", use_container_width=True)

result_container = st.container()

if btn_query and input_title.strip():
    name = input_title.strip()
    with result_container:
        if name in cache:
            item = cache[name]
            st.success(f"✅读取缓存：《{name}》")
        else:
            with st.spinner("AI正在解析古诗文，请稍候……"):
                item = get_poem_analysis(name)
                if item.get("error"):
                    st.error(item["msg"])
                else:
                    cache[name] = item
                    save_cache(cache)
                    st.success(f"✅解析完成，已保存缓存《{name}》")
        if not item.get("error"):
            st.markdown(f"**📖原文**\n{item.get('原文','')}")
            st.divider()
            st.markdown(f"**📝重点字词**\n{item.get('重点字词','')}")
            st.divider()
            st.markdown(f"**📄译文**\n{item.get('译文','')}")
            st.divider()
            st.markdown(f"**🎯中心主旨**\n{item.get('中心主旨','')}")
            st.divider()
            st.markdown(f"**⭐必考名句**\n{item.get('必考名句','')}")
            st.divider()
            st.markdown(f"**❓简答考题**\n{item.get('简答考题','暂无简答考题')}")

if btn_show_list:
    st.info(f"已缓存篇目：{'、'.join(cache.keys())}" if cache else "暂无缓存")

st.markdown("---")

# ==========2 背诵自测模块 ==========
st.header("🧠背诵自测模式")
if cache:
    select_poem = st.selectbox("选择要背诵的篇目", list(cache.keys()))
    hide_text = st.checkbox("🚫隐藏原文，开始自测", value=False)
    poem_item = cache[select_poem]
    if not hide_text:
        st.markdown(f"### 原文\n{poem_item.get('原文','')}")
    else:
        st.warning("原文已隐藏！凭记忆背诵，取消勾选查看原文")
    st.divider()
    st.markdown(f"📝重点字词：\n{poem_item.get('重点字词','')}")
    st.markdown(f"📄译文：\n{poem_item.get('译文','')}")
    st.markdown(f"🎯主旨：{poem_item.get('中心主旨','')}")
    st.markdown(f"⭐必考名句：{poem_item.get('必考名句','')}")
else:
    st.info("请先查询古诗文生成缓存，才能使用背诵自测")

st.markdown("---")

# ==========3 缓存&导出TXT模块 ==========
st.header("📂缓存与导出")
all_output = ""
for title, content in cache.items():
    all_output += f"================《{title}》================\n"
    all_output += f"【原文】\n{content.get('原文','')}\n\n"
    all_output += f"【重点字词】\n{content.get('重点字词','')}\n\n"
    all_output += f"【译文】\n{content.get('译文','')}\n\n"
    all_output += f"【中心主旨】\n{content.get('中心主旨','')}\n\n"
    all_output += f"【必考名句】\n{content.get('必考名句','')}\n\n"
    exam_q = content.get("简答考题", "暂无简答考题")
    all_output += f"【简答考题】\n{exam_q}\n\n"

st.download_button(
    label="📥下载全部考点为TXT文件",
    data=all_output,
    file_name="古诗文全部考点.txt",
    mime="text/plain"
)
st.text_area("导出预览", value=all_output[:2200], height=300)
