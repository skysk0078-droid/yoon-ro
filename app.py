import streamlit as st
import pandas as pd
import requests
import os
from datetime import date

st.set_page_config(page_title="나만의 캐릭터 옷장", page_icon="🧥", layout="centered")

# 포근한 크림 톤 감성 디자인 (CSS)
st.markdown("""
<style>
    .stApp { background-color: #FAF6F0; }
    .weather-card {
        background-color: #FFFFFF;
        padding: 20px;
        border-radius: 18px;
        box-shadow: 0 4px 12px rgba(0,0,0,0.05);
        text-align: center;
        margin-bottom: 16px;
        border: 1px solid #EFE7DC;
    }
    .speech-bubble {
        background-color: #FFFDF9;
        border: 2px solid #E2D4C0;
        border-radius: 18px;
        padding: 18px 22px;
        margin-top: 12px;
        margin-bottom: 20px;
        font-size: 16px;
        line-height: 1.6;
        color: #4A3F35;
    }
    .diff-badge {
        display: inline-block;
        background-color: #FFE8D6;
        color: #C85A17;
        font-weight: bold;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 14px;
        margin-top: 8px;
    }
    .char-placeholder {
        background-color: #F3EBE1;
        border: 2px dashed #D5C3AE;
        border-radius: 20px;
        padding: 36px 20px;
        text-align: center;
        color: #6B5B4B;
    }
    .past-card {
        background-color: #FFF9F2;
        border-left: 5px solid #D99B66;
        border-radius: 10px;
        padding: 14px 16px;
        margin-bottom: 10px;
        color: #4A3F35;
    }
</style>
""", unsafe_allow_html=True)

st.title("🧥 나만의 캐릭터 옷장")
st.caption("실시간 기온과 과거 내 체감 기록을 보며 오늘의 겉옷을 골라보세요.")

FILE_NAME = "outfit_log.csv"
COLUMNS = ["날짜", "지역", "기온", "최저", "최고", "입은옷", "체감", "메모"]

# 기록 불러오기 / 저장하기
def load_log():
    if os.path.exists(FILE_NAME):
        df = pd.read_csv(FILE_NAME)
        for col in ["날짜", "지역", "입은옷", "체감", "메모"]:
            if col in df.columns:
                df[col] = df[col].fillna("").astype(str)
        for col in ["기온", "최저", "최고"]:
            if col in df.columns:
                df[col] = pd.to_numeric(df[col], errors="coerce").fillna(0.0)
        return df
    return pd.DataFrame(columns=COLUMNS)

def save_log(df):
    df.to_csv(FILE_NAME, index=False, encoding="utf-8-sig")

def get_weather_desc(code):
    if code == 0:
        return "☀️ 맑음"
    elif code in [1, 2, 3]:
        return "⛅ 구름 조금"
    elif code in [45, 48]:
        return "🌫️ 안개"
    elif code in [51, 53, 55, 61, 63, 65, 80, 81, 82]:
        return "🌧️ 비"
    elif code in [71, 73, 75, 77, 85, 86]:
        return "❄️ 눈"
    return "☁️ 흐림"

KOREA_CITIES = {
    "서울": (37.5665, 126.9780),
    "대전": (36.3504, 127.3845),
    "유성구": (36.3622, 127.3565),
    "부산": (35.1796, 129.0756),
    "인천": (37.4563, 126.7052),
    "대구": (35.8714, 128.6014),
    "광주": (35.1595, 126.8526),
    "울산": (35.5384, 129.3114),
    "세종": (36.4800, 127.2890),
    "수원": (37.2636, 127.0286),
    "제주": (33.4996, 126.5312),
    "강릉": (37.7519, 128.8761),
    "전주": (35.8242, 127.1480),
    "청주": (36.6424, 127.4890),
    "천안": (36.8151, 127.1139),
    "창원": (35.2280, 128.6811),
    "포항": (36.0190, 129.3435),
}

@st.cache_data(ttl=600)
def fetch_weather(city_name):
    clean_name = (
        city_name.strip()
        .replace("특별시", "")
        .replace("광역시", "")
        .replace("특별자치시", "")
        .replace("시", "")
    )

    if clean_name in KOREA_CITIES:
        lat, lon = KOREA_CITIES[clean_name]
        display_name = clean_name
    else:
        geo_res = requests.get(
            "https://geocoding-api.open-meteo.com/v1/search",
            params={"name": city_name.strip(), "count": 1, "language": "ko", "format": "json"},
            timeout=10
        ).json()

        if "results" not in geo_res or len(geo_res["results"]) == 0:
            return None

        loc = geo_res["results"][0]
        lat, lon = loc["latitude"], loc["longitude"]
        display_name = loc.get("name", city_name)

    weather_url = (
        f"https://api.open-meteo.com/v1/forecast?"
        f"latitude={lat}&longitude={lon}"
        f"&current=temperature_2m,weather_code"
        f"&daily=temperature_2m_max,temperature_2m_min,precipitation_probability_max"
        f"&timezone=Asia%2FSeoul&forecast_days=1"
    )
    w_res = requests.get(weather_url, timeout=10).json()

    return {
        "city": display_name,
        "current": w_res["current"]["temperature_2m"],
        "code": w_res["current"]["weather_code"],
        "t_max": w_res["daily"]["temperature_2m_max"][0],
        "t_min": w_res["daily"]["temperature_2m_min"][0],
        "rain_prob": w_res["daily"]["precipitation_probability_max"][0]
    }

def get_outfit_guide(temp, diff, rain_prob):
    if temp < 5:
        tier = ("winter.png", "🧣", "한겨울 추위", "두꺼운 패딩이나 롱코트에 목도리까지 따뜻하게 챙겨 입어!")
    elif temp < 12:
        tier = ("chilly.png", "🧥", "쌀쌀한 날씨", "니트나 맨투맨 위에 코트나 경량패딩을 걸쳐주면 딱 좋아.")
    elif temp < 18:
        tier = ("cool.png", "🧶", "선선한 날씨", "가디건이나 트렌치코트, 얇은 자켓으로 가볍게 레이어드해 봐!")
    elif temp < 23:
        tier = ("mild.png", "👕", "포근한 날씨", "긴팔 티셔츠나 셔츠 하나로도 활동하기 쾌적한 기온이야.")
    else:
        tier = ("hot.png", "🩳", "더운 날씨", "시원한 반팔이나 린넨 소재로 가볍게 입는 게 최고야!")

    filename, emoji, label, comment = tier

    extra = []
    if diff >= 10:
        extra.append(f"오늘 일교차가 <b>{diff:.1f}°C</b>나 벌어져! 벗고 입기 편한 겉옷이 꼭 필요해.")
    if rain_prob >= 40:
        extra.append(f"강수 확률이 <b>{rain_prob}%</b>니 작은 우산도 가방에 챙겨두자 ☔")

    full_comment = comment + ("<br><br>" + " ".join(extra) if extra else "")
    return filename, emoji, label, full_comment

# 공통 데이터 준비
df_log = load_log()
city = st.text_input("어느 지역 날씨를 볼까요?", value="대전", placeholder="예: 대전, 서울, 부산, 제주")

data = None
if city.strip():
    try:
        data = fetch_weather(city.strip())
    except Exception:
        st.error("날씨 서버 연결이 잠시 원활하지 않습니다. 잠시 후 다시 시도해 주세요.")

# 상단 2개 탭 구성
tab1, tab2 = st.tabs(["🌤️ 오늘의 코디", "🧥 체감 기록장"])

# ==========================================
# 탭 1: 오늘의 코디 & 비슷한 날씨 과거 기록
# ==========================================
with tab1:
    if data is None:
        st.warning("지역을 찾지 못했어요. '대전', '서울', '유성구'처럼 시·구 단위로 입력해 보세요.")
    else:
        diff = data["t_max"] - data["t_min"]
        weather_text = get_weather_desc(data["code"])
        filename, emoji, label, comment = get_outfit_guide(data["current"], diff, data["rain_prob"])

        # 날씨 요약 카드
        st.markdown(
            f'<div class="weather-card">'
            f'<div style="font-size: 16px; color: #7A6E62;">📍 {data["city"]} · {weather_text}</div>'
            f'<div style="font-size: 42px; font-weight: bold; color: #3D3128; margin: 6px 0;">{data["current"]:.1f}°C</div>'
            f'<div style="font-size: 15px; color: #5C5046;">최저 <b>{data["t_min"]:.1f}°C</b> / 최고 <b>{data["t_max"]:.1f}°C</b> · 강수확률 <b>{data["rain_prob"]}%</b></div>'
            f'<div class="diff-badge">오늘 일교차 {diff:.1f}°C</div>'
            f'</div>',
            unsafe_allow_html=True
        )

        # 캐릭터 영역
        img_path = os.path.join("images", filename)
        if os.path.exists(img_path):
            st.image(img_path, use_container_width=True)
        else:
            st.markdown(
                f'<div class="char-placeholder">'
                f'<div style="font-size: 64px; margin-bottom: 8px;">{emoji}</div>'
                f'<div style="font-size: 18px; font-weight: bold;">[{label}] 캐릭터 대기 중</div>'
                f'</div>',
                unsafe_allow_html=True
            )
            st.caption("나중에 images 폴더에 " + filename + " 파일을 넣으면 내 캐릭터가 나타나요!")

        # 캐릭터 말풍선
        st.markdown(
            f'<div class="speech-bubble">💬 <b>오늘의 코디 한마디:</b><br>{comment}</div>',
            unsafe_allow_html=True
        )

        # 과거 비슷한 날씨(±3°C) 내 기록 자동 소환
        st.subheader("💡 과거 비슷한 날씨의 내 기록")
        if df_log.empty:
            st.info("아직 저장된 체감 기록이 없어요. [🧥 체감 기록장] 탭에서 오늘 입은 옷을 기록해 보세요!")
        else:
            similar = df_log[df_log["기온"].sub(data["current"]).abs() <= 3.0].iloc[::-1].head(3)
            if similar.empty:
                st.caption("오늘 기온(±3°C)과 비슷한 과거 기록이 아직 없습니다.")
            else:
                for _, row in similar.iterrows():
                    memo_html = f"<br><span style='font-size:13px; color:#7A6E62;'>메모: {row['메모']}</span>" if row["메모"] else ""
                    st.markdown(
                        f'<div class="past-card">'
                        f'<b>{row["날짜"]} ({row["지역"]})</b> · 당시 {row["기온"]:.1f}°C (최저 {row["최저"]:.1f}°C / 최고 {row["최고"]:.1f}°C)<br>'
                        f'👕 <b>{row["입은옷"]}</b> — <b>{row["체감"]}</b>'
                        f'{memo_html}'
                        f'</div>',
                        unsafe_allow_html=True
                    )

# ==========================================
# 탭 2: 오늘의 체감 기록하기 & 전체 기록 보기
# ==========================================
with tab2:
    st.subheader("✍️ 오늘의 옷차림 기록하기")

    default_city = data["city"] if data else city.strip()
    default_temp = float(data["current"]) if data else 15.0
    default_min = float(data["t_min"]) if data else 10.0
    default_max = float(data["t_max"]) if data else 20.0

    with st.form("outfit_form", clear_on_submit=True):
        col1, col2 = st.columns(2)
        with col1:
            log_date = st.date_input("날짜", value=date.today())
        with col2:
            log_temp = st.number_input("기록 기온 (°C)", value=default_temp, step=0.5)

        outfit = st.text_input("오늘 입은 옷", placeholder="예: 얇은 니트 + 경량패딩 + 목도리")
        feeling = st.radio("실제 체감은 어땠나요?", ["🥶 추웠음", "😊 딱 좋음", "🥵 더웠음"], index=1, horizontal=True)
        memo = st.text_input("한 줄 메모 (선택)", placeholder="예: 해 지니까 바람이 차서 목도리하길 잘함")

        submitted = st.form_submit_button("💾 내 옷장 기록에 저장하기", type="primary", use_container_width=True)

        if submitted:
            if outfit.strip():
                new_row = pd.DataFrame([{
                    "날짜": str(log_date),
                    "지역": default_city,
                    "기온": log_temp,
                    "최저": default_min,
                    "최고": default_max,
                    "입은옷": outfit.strip(),
                    "체감": feeling,
                    "메모": memo.strip()
                }])
                df_log = pd.concat([df_log, new_row], ignore_index=True)
                save_log(df_log)
                st.success("오늘의 코디 기록이 저장되었습니다!")
                st.rerun()
            else:
                st.warning("오늘 입은 옷을 입력해 주세요.")

    st.divider()
    st.subheader(f"📖 누적 체감 기록 (총 {len(df_log)}건)")

    if df_log.empty:
        st.caption("아직 쌓인 기록이 없습니다.")
    else:
        for idx, row in df_log.iloc[::-1].iterrows():
            with st.container(border=True):
                c1, c2 = st.columns([5, 1])
                with c1:
                    st.markdown(f"**{row['날짜']}** · {row['지역']} ({row['기온']:.1f}°C) · **{row['체감']}**")
                    st.write(f"👕 {row['입은옷']}")
                    if row["메모"]:
                        st.caption(f"메모: {row['메모']}")
                with c2:
                    if st.button("🗑️", key=f"del_log_{idx}", help="기록 삭제"):
                        df_log = df_log.drop(idx).reset_index(drop=True)
                        save_log(df_log)
                        st.rerun()