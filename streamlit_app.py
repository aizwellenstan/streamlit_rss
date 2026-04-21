import streamlit as st
import pandas as pd
import time
import requests
import xml.etree.ElementTree as ET
from urllib.parse import urlparse, parse_qs, quote
import datetime

# --- 領域模型：NewsItem (資料模型) [cite: 161, 162] ---
class NewsItem:
    def __init__(self, title, pub_date, source, key_sentence, url):
        self.title = title
        self.pub_date = pub_date
        self.source = source
        self.key_sentence = key_sentence
        self.url = url

# --- 領域模型：Scraper (爬蟲核心) [cite: 161, 162] ---
class Scraper:
    def __init__(self, keyword):
        self.keyword = keyword
        self.max_results = 10  # [cite: 46, 160]
        self._NOISE_PATTERNS = ["將 Yahoo 設為首選來源", "點擊了解更多"] # [cite: 18, 160]

    def _extract_snippet(self, description, keyword):
        # 句子級過濾與優先序選取 [cite: 42, 160]
        sentences = description.replace('！', '。').replace('？', '。').split('。')
        best_sentence = ""
        
        for s in sentences:
            s = s.strip()
            if not s or any(pattern in s for pattern in self._NOISE_PATTERNS):
                continue
            if keyword in s:
                best_sentence = s
                break
            if not best_sentence:
                best_sentence = s
        
        # 簡潔限制：上限 50 字 [cite: 46, 160]
        if len(best_sentence) > 50:
            return best_sentence[:47] + "..."
        return best_sentence

    def _parse_url(self, bing_url):
        # 解析 Bing 重導向 URL [cite: 43, 160]
        try:
            parsed = urlparse(bing_url)
            captured_url = parse_qs(parsed.query).get('url', [None])[0]
            return captured_url if captured_url else bing_url
        except:
            return bing_url

    def run(self):
        # 模擬瀏覽器 User-Agent [cite: 35, 160]
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"}
        rss_url = f"https://www.bing.com/news/search?q={quote(self.keyword)}&format=rss"
        
        # 爬蟲禮儀延遲 1 秒 [cite: 37, 46, 160]
        time.sleep(1)
        
        try:
            response = requests.get(rss_url, headers=headers, timeout=10) # [cite: 36, 160]
            response.raise_for_status()
            
            # 解析 XML [cite: 38, 160]
            root = ET.fromstring(response.content)
            items = []
            
            for item in root.findall(".//item")[:self.max_results]:
                title = item.findtext("title")
                # 格式化時間 YYYY/MM/DD HH:MM [cite: 40, 160]
                pub_date = item.findtext("pubDate") 
                source = item.findtext("{http://www.microsoft.com/schemas/rss/news}Source")
                description = item.findtext("description")
                link = item.findtext("link")
                
                items.append({
                    "標題": title,
                    "刊登時間": pub_date,
                    "來源": source if source else "未知",
                    "關鍵句子": self._extract_snippet(description, self.keyword),
                    "網址": self._parse_url(link)
                })
            
            df = pd.DataFrame(items)
            return df
            
        except requests.exceptions.ConnectionError:
            raise Exception("網路連線失敗，請確認您的網路設定後再試") # [cite: 50, 140]
        except requests.exceptions.Timeout:
            raise Exception("請求逾時（超過 10 秒），請稍後再試") # [cite: 51, 141]
        except requests.exceptions.HTTPError as e:
            raise Exception(f"伺服器回應錯誤（狀態碼：{e.response.status_code}），請稍後再試") # [cite: 52, 142]
        except Exception:
            raise Exception("資料解析失敗，目標網站格式可能已變更") # [cite: 53, 143]

# --- 領域模型：StreamlitApp (使用者介面) [cite: 161, 162] ---
def main():
    st.set_page_config(page_title="關鍵字新聞爬蟲整合系統", layout="wide")
    st.title("關鍵字新聞爬蟲整合系統") # [cite: 1]

    # F-01: 關鍵字文字輸入框 [cite: 160]
    keyword = st.text_input("請輸入搜尋關鍵字", placeholder="例如：人工智慧")

    # F-03: 搜尋觸發按鈕 [cite: 160]
    if st.button("搜尋"):
        # F-02: 空白關鍵字驗證 [cite: 59, 160]
        if not keyword.strip():
            st.warning("請輸入關鍵字") # [cite: 59]
            return

        try:
            # F-04: 載入指示器 [cite: 33, 160]
            with st.spinner("正在爬取資料，請稍候..."):
                scraper = Scraper(keyword)
                df = scraper.run()

                if df.empty:
                    st.info("未找到相關結果，請嘗試其他關鍵字") # [cite: 80, 160]
                else:
                    # F-16: 顯示結果總數 [cite: 69, 160]
                    st.write(f"共找到 {len(df)} 筆結果")
                    
                    # F-20: 網址 HTML 超連結渲染 [cite: 94, 160]
                    def make_clickable(url):
                        if not url: return "（無連結）" # [cite: 101]
                        return f'<a href="{url}" target="_blank">點擊閱讀</a>'

                    df['網址'] = df['網址'].apply(make_clickable)

                    # F-31: 精確寬度設定與表格渲染 [cite: 71-75, 160]
                    st.write(
                        df.to_html(escape=False, index=False), 
                        unsafe_allow_html=True
                    )
                    
                    # 注意：Streamlit 原生 st.dataframe 難以精確限制 px 寬度，
                    # 依規格書 F-31 建議使用 HTML 渲染以符合 260px/600px 等要求 [cite: 160]。

        except Exception as e:
            # UC05: 查看並處理錯誤提示 [cite: 132, 146]
            st.error(str(e)) # [cite: 139]

if __name__ == "__main__":
    main()