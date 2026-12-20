"""Giao diện demo phát hiện SQL Injection (Streamlit).

Chạy:  streamlit run app/streamlit_app.py

Chức năng bắt buộc của MVP (đã chốt): dán request, tải file log, mẫu có sẵn,
kết quả cảnh báo (nhãn, % nghi ngờ, mức, đoạn đáng ngờ, dấu hiệu), thanh chỉnh ngưỡng.
Nếu chưa có models/xgb_sqli.joblib, app dùng baseline luật và hiện cảnh báo rõ ràng.
Bản demo giao diện đã duyệt: xem docs/TASKS.md (mảng 4).
"""
import sys
from pathlib import Path
from datetime import datetime

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

import pandas as pd  # noqa: E402
import streamlit as st  # noqa: E402

from sqli.explain import highlight_html, signals  # noqa: E402
from sqli.model_io import DEFAULT_MODEL_PATH, load_detector  # noqa: E402
from sqli.preprocess import prepare, split_requests  # noqa: E402

SAMPLES = {
    "Bình thường": "GET /search?q=laptop+gia+re&page=2 HTTP/1.1\nHost: shop.example.com",
    "Tên có dấu nháy": "POST /login HTTP/1.1\nHost: shop.example.com\nContent-Type: application/x-www-form-urlencoded\n\nusername=O%27Brien&password=abc123",
    "SQLi cơ bản": "GET /login?user=admin%27%20OR%20%271%27%3D%271%27%20--%20&pass=x HTTP/1.1\nHost: shop.example.com",
    "UNION SELECT": "GET /products?id=1%20UNION%20SELECT%20username,password%20FROM%20users-- HTTP/1.1\nHost: shop.example.com",
    "Trì hoãn thời gian": "GET /items?id=1;%20SELECT%20SLEEP(5)-- HTTP/1.1\nHost: shop.example.com",
    "Lách bằng mã hóa": "GET /search?q=1%2527%2520UN/**/ION%2520SEL/**/ECT%2520NULL-- HTTP/1.1\nHost: shop.example.com",
    "Mẫu khó": "POST /login HTTP/1.1\nHost: shop.example.com\nContent-Type: application/x-www-form-urlencoded\n\nusername=admin%27--&password=x",
}
HIGH = 0.75  # mức cao; sẽ định lại theo điểm số thật của mô hình

st.set_page_config(page_title="Phát hiện SQL Injection", layout="wide")


# Kiểm tra phiên bản file mô hình
def model_version(path):
    try:
        info = path.stat()
    except FileNotFoundError:
        return None
    return info.st_mtime_ns, info.st_size


# Chỉ lưu một phiên bản mô hình trong cache
@st.cache_resource(max_entries=1)
def get_detector(path, version):
    return load_detector(path)


model_path = Path(DEFAULT_MODEL_PATH)
version = model_version(model_path)

# Nạp lại mô hình khi phiên bản thay đổi
det = get_detector(str(model_path), version)
# Tự động kiểm tra mô hình mỗi 5 giây
@st.fragment(run_every=5)
def watch_model():
    current_version = model_version(model_path)

    if current_version != version:
        st.rerun()

    st.caption(
        f"Kiểm tra mô hình lúc: {datetime.now():%H:%M:%S}"
    )


with st.sidebar:
    watch_model()

def level(score, thr):
    if score < thr:
        return "Bình thường", "ok"
    return ("Nghi SQLi, mức cao", "bad") if score >= HIGH else ("Nghi SQLi, mức trung bình", "warn")


st.title("Phát hiện SQL Injection trong HTTP request")
st.caption("Nghiên cứu và xây dựng công cụ phát hiện SQL Injection bằng Machine Learning")
if det.is_baseline:
    st.warning("Chưa có file mô hình (models/xgb_sqli.joblib). Đang dùng baseline luật, "
               "chưa phải mô hình ML. Huấn luyện bằng: python -m sqli.train train-xgb")
else:
    st.info(f"Đang dùng: {det.name}")

# Ngưỡng mặc định của bộ phát hiện
default_thr = int(round(min(max(det.threshold, 0.05), 0.95) * 100))

st.sidebar.header("Cấu hình phát hiện")

# Hiển thị ngưỡng đề xuất
st.sidebar.info(f"Ngưỡng đề xuất: {default_thr}%")

# Đặt lại ngưỡng
if st.sidebar.button("Đặt lại ngưỡng đề xuất"):
    st.session_state["threshold"] = default_thr

# Tự động đồng bộ ngưỡng khi thay đổi mô hình
if (
    "model_version" not in st.session_state
    or st.session_state["model_version"] != version
):
    st.session_state["threshold"] = default_thr
    st.session_state["model_version"] = version

# Điều chỉnh ngưỡng với bước nhảy 1%
thr = st.sidebar.slider(
    "Ngưỡng cảnh báo (%)",
    min_value=5,
    max_value=95,
    step=1,
    format="%d%%",
    key="threshold",
) / 100

st.sidebar.caption(
    "Giảm ngưỡng giúp phát hiện nhiều trường hợp nghi ngờ hơn "
    "nhưng có thể tăng cảnh báo sai. "
    "Tăng ngưỡng giúp giảm cảnh báo sai nhưng có thể bỏ sót."
)

tab_one, tab_file = st.tabs(["Một request", "File log"])
# Hiển thị thông tin và giới hạn của công cụ
st.sidebar.divider()

with st.sidebar.expander("⚠️ Giới hạn của công cụ"):
    st.markdown("""
    **1. Phạm vi phát hiện**

    Công cụ hỗ trợ phát hiện dấu hiệu SQL Injection
    trong HTTP request và dữ liệu đầu vào.

    **2. Độ chính xác**

    Kết quả có thể xuất hiện hai loại sai số:

    - False Positive: Cảnh báo nhầm dữ liệu bình thường.
    - False Negative: Bỏ sót dữ liệu tấn công.

    **3. Giới hạn mô hình**

    Khả năng phát hiện của mô hình ML phụ thuộc vào
    chất lượng và mức độ đa dạng của dữ liệu huấn luyện.

    **4. Kỹ thuật mã hóa**

    Các dữ liệu được mã hóa nhiều lớp hoặc biến đổi
    phức tạp có thể làm giảm khả năng phát hiện.

    **5. Ý nghĩa điểm nghi ngờ**

    Điểm nghi ngờ phản ánh mức đánh giá của bộ phát hiện,
    không đảm bảo xác suất tấn công thực tế.

    **6. Mục đích sử dụng**

    Công cụ phục vụ nghiên cứu và hỗ trợ phân tích
    an toàn thông tin. Kết quả cần được kiểm chứng
    trước khi đưa ra quyết định bảo mật.
    """)

    if det.is_baseline:
        st.warning(
            "Đang sử dụng bộ luật cơ sở. "
            "Kết quả hiện tại chưa được đánh giá "
            "bằng mô hình Machine Learning."
        )
    else:
        st.info(f"Bộ phát hiện hiện tại: {det.name}")

with tab_one:
       # Hiển thị các mẫu với bố cục tự động xuống dòng
    st.markdown("#### Mẫu có sẵn")

    with st.container(horizontal=True, gap="small"):
        for name, text in SAMPLES.items():
            if st.button(
                name,
                key=f"s_{name}",
                help=f"Sử dụng mẫu: {name}",
            ):
                st.session_state["raw"] = text
    st.session_state.setdefault("raw", SAMPLES["SQLi cơ bản"])
    raw = st.text_area("Dán HTTP request thô, hoặc chỉ một đoạn tham số / payload",
                       key="raw", height=220)
    if raw.strip():
        score = float(det.score([raw])[0])
        label, kind = level(score, thr)
        pct = round(score * 100)
        {"ok": st.success, "warn": st.warning, "bad": st.error}[kind](
            f"**{label}** · điểm nghi ngờ {pct}% · ngưỡng {round(thr * 100)}%")
        st.progress(min(max(score, 0.0), 1.0))
        html_text, layers = highlight_html(raw)
        st.markdown("**Phần được phân tích**" + (f" (đã giải mã {layers} lớp)" if layers else ""))
        st.markdown(f'<pre style="white-space:pre-wrap;overflow-wrap:anywhere">{html_text}</pre>',
                    unsafe_allow_html=True)
        st.caption("Đỏ: mẫu tấn công. Vàng: ký tự / từ khóa cần chú ý.")
        sig = signals(raw)
        st.markdown("**Dấu hiệu phát hiện**")
        if sig:
            st.table(pd.DataFrame(sig))
        else:
            st.write("Không thấy dấu hiệu SQL Injection trong đường dẫn, tham số hoặc body.")

with tab_file:
    up = st.file_uploader("Tải file log (txt, log, csv)", type=["txt", "log", "csv"])
    if st.button("Dùng file log mẫu"):
        st.session_state["log_text"] = "\n\n".join(SAMPLES.values())
        st.session_state["log_name"] = "file log mẫu"
    if up is not None:
        st.session_state["log_text"] = up.getvalue().decode("utf-8", errors="replace")
        st.session_state["log_name"] = up.name
    if "log_text" in st.session_state:
        reqs = split_requests(st.session_state["log_text"])[:500]
        scores = det.score(reqs)
        df = pd.DataFrame({
            "#": range(1, len(reqs) + 1),
            "Request (đã giải mã)": [(prepare(r).method + " " + prepare(r).decoded.replace("\n", " ⏎ "))[:110] for r in reqs],
            "Điểm (%)": [round(s * 100) for s in scores],
            "Kết quả": [level(s, thr)[0] for s in scores],
        })
        warn = int((scores >= thr).sum())
        a, b, c = st.columns(3)
        a.metric("Tổng request", len(df))
        b.metric("Bị cảnh báo", warn)
        c.metric("Bình thường", len(df) - warn)
        only = st.checkbox("Chỉ hiện request bị cảnh báo")
        view = df[df["Kết quả"] != "Bình thường"] if only else df
        st.dataframe(view, use_container_width=True, hide_index=True)
        st.download_button("Tải kết quả (CSV)", df.to_csv(index=False).encode("utf-8"),
                           file_name="ket_qua_sqli.csv", mime="text/csv")
        st.caption(f"Đang xem: {st.session_state.get('log_name', '')} (tối đa 500 request mỗi lần)")
