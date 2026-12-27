"""Giao diện demo phát hiện SQL Injection (Streamlit).

Chạy:  streamlit run app/streamlit_app.py

Chức năng bắt buộc của MVP (đã chốt): dán request, tải file log, mẫu có sẵn,
kết quả cảnh báo (nhãn, % nghi ngờ, mức, đoạn đáng ngờ, dấu hiệu), thanh chỉnh ngưỡng.
Nếu chưa có models/xgb_sqli.joblib, app dùng baseline luật và hiện cảnh báo rõ ràng.
Bản demo giao diện đã duyệt: xem docs/TASKS.md (mảng 4).
"""
import sys
from io import StringIO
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
HIGH = 0.75  # mức cao; sẽ định lại theo điểm số thật của mô hình  # TODO #13: chốt sau khi có mô hình cuối (#12)

st.set_page_config(
    page_title="SQLi Detection | Security Dashboard",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)
# Thiết lập giao diện tổng thể
st.markdown("""
<style>
    /* Khoảng cách nội dung chính */
    .block-container {
        padding-top: 3.5rem;
        padding-bottom: 2rem;
        max-width: 1500px;
    }

    /* Tiêu đề chính */
    .dashboard-title {
        font-size: clamp(24px, 2.5vw, 34px);
        font-weight: 700;
        line-height: 1.3;
        margin-bottom: 6px;
    }

    /* Mô tả đề tài */
    .dashboard-subtitle {
        font-size: 15px;
        opacity: 0.75;
        line-height: 1.6;
        margin-bottom: 18px;
    }

    /* Nút chức năng */
    div.stButton > button {
        border-radius: 8px;
        font-weight: 500;
        transition: border-color 0.2s ease;
    }

    div.stButton > button:hover {
        border-color: #3B82F6;
    }

    /* Khung nhập dữ liệu */
    .stTextArea textarea {
        font-family: Consolas, monospace;
        font-size: 14px;
        line-height: 1.6;
    }

    /* Thẻ thống kê */
    /* Thẻ thống kê */
[data-testid="stMetric"] {
    background: rgba(128, 128, 128, 0.06);
    border: 1px solid rgba(128, 128, 128, 0.22);
    border-radius: 14px;
    padding: 18px;
    transition: border-color 0.2s ease;
}

/* Hiệu ứng khi đưa chuột vào */
[data-testid="stMetric"]:hover {
    border-color: #3B82F6;
}

/* Tiêu đề thẻ */
[data-testid="stMetricLabel"] p {
    font-size: 14px;
    font-weight: 500;
}

/* Giá trị thống kê */
[data-testid="stMetricValue"] {
    font-size: clamp(20px, 2vw, 30px);
    font-weight: 700;
}

    /* Khoảng cách sidebar */
    [data-testid="stSidebar"] .stMarkdown p {
        line-height: 1.55;
    }
</style>
""", unsafe_allow_html=True)

# Kiểm tra phiên bản file mô hình
BASELINE_THRESHOLD = 0.925  # Ngưỡng chọn trên validation, results/baseline_0767c35.csv


def read_requests(text, name):
    if not name.lower().endswith(".csv"):
        return split_requests(text)
    try:
        frame = pd.read_csv(StringIO(text), dtype=str, keep_default_na=False)
    except pd.errors.EmptyDataError:
        return []
    except pd.errors.ParserError as exc:
        raise ValueError("Không đọc được CSV. Hãy kiểm tra dấu phân cách và dấu nháy.") from exc
    if "request" not in frame:
        raise ValueError("File CSV phải có cột 'request'.")
    return [raw for raw in frame["request"] if raw.strip()]


def format_threshold(value):
    return f"{value:.2%}".replace(".", ",")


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



def level(score, thr):
    if score < thr:
        return "Bình thường", "ok"
    return ("Nghi SQLi, mức cao", "bad") if score >= HIGH else ("Nghi SQLi, mức trung bình", "warn")


# Tiêu đề dashboard
st.markdown("""
<div class="dashboard-title">
    Phát hiện SQL Injection
</div>

<div class="dashboard-subtitle">
    Hệ thống phân tích HTTP request và phát hiện dấu hiệu
    SQL Injection bằng Machine Learning
</div>
""", unsafe_allow_html=True)
# Trạng thái bộ phát hiện
if det.is_baseline:
    st.warning(
        "**Chế độ Baseline** — Đang sử dụng bộ luật cơ sở. "
        "Chưa nạp mô hình Machine Learning.",
        icon="⚠️",
    )
else:
    st.success(
        f"**Mô hình đang hoạt động** — {det.name}",
        icon="✅",
    )

# Ngưỡng mặc định của bộ phát hiện
default_thr = BASELINE_THRESHOLD if det.is_baseline else det.threshold

# Cấu hình sidebar
st.sidebar.header("Cấu hình phát hiện")

# Trạng thái bộ phát hiện
if det.is_baseline:
    st.sidebar.caption("Bộ phát hiện: Baseline luật")
else:
    st.sidebar.caption(f"Bộ phát hiện: {det.name}")

# Hiển thị ngưỡng đề xuất
st.sidebar.info(f"Ngưỡng đề xuất: **{format_threshold(default_thr)}**")


def reset_threshold():
    # Chỉ làm tròn vị trí thanh trượt. Điểm được so với ngưỡng gốc.
    st.session_state["threshold"] = round(min(max(default_thr * 100, 1.0), 95.0), 2)
    st.session_state["manual_threshold"] = None


def use_slider_threshold():
    st.session_state["manual_threshold"] = st.session_state["threshold"] / 100


# Đồng bộ ngưỡng khi mô hình thay đổi
if (
    "manual_threshold" not in st.session_state
    or st.session_state["model_version"] != version
):
    reset_threshold()
    st.session_state["model_version"] = version


# Thanh điều chỉnh ngưỡng
st.sidebar.slider(
    "Ngưỡng cảnh báo (%)",
    min_value=1.0,
    max_value=95.0,
    step=0.01,
    format="%.2f%%",
    key="threshold",
    on_change=use_slider_threshold,
)
thr = st.session_state["manual_threshold"]
if thr is None:
    thr = default_thr

# Nút đặt lại ngưỡng
st.sidebar.button(
    "↺ Đặt lại ngưỡng đề xuất",
    on_click=reset_threshold,
    width="stretch",
)

# Giải thích ngưỡng
with st.sidebar.expander("Giải thích ngưỡng"):
    st.markdown("""
    **Ngưỡng thấp**
    - Tăng độ nhạy phát hiện.
    - Có thể tăng cảnh báo nhầm.

    **Ngưỡng cao**
    - Giảm cảnh báo nhầm.
    - Có thể bỏ sót tấn công.
    """)

tab_one, tab_file = st.tabs(["Một request", "File log"])
# Hiển thị thông tin và giới hạn của công cụ


with st.sidebar.expander("⚠️ Giới hạn của công cụ"):
    st.markdown("""
    **1. Phạm vi phát hiện**

    Công cụ hỗ trợ phát hiện dấu hiệu SQL Injection
    trong HTTP request và dữ liệu đầu vào.

    Chỉ kiểm tra đường dẫn, tham số, body và giá trị Cookie.
    **Không** kiểm tra các header khác (User-Agent, Referer...),
    nên SQL Injection nằm trong các header đó sẽ bị bỏ sót.

    **2. Độ chính xác**

    Kết quả có thể xuất hiện hai loại sai số:

    - False Positive: Cảnh báo nhầm dữ liệu bình thường.
    - False Negative: Bỏ sót dữ liệu tấn công.

    **3. Giới hạn mô hình**

    Khả năng phát hiện của mô hình ML phụ thuộc vào
    chất lượng và mức độ đa dạng của dữ liệu huấn luyện.

    Đoạn code SQL hợp lệ do người dùng gửi (ví dụ câu hỏi
    hoặc bài tập SQL) sẽ bị **báo nhầm** là tấn công, vì nội
    dung giống hệt SQL Injection.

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
# Thông tin cập nhật hệ thống
with st.sidebar:
    st.divider()
    watch_model()
    st.caption("Tự động kiểm tra mỗi 5 giây")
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
    # Khởi tạo nội dung mặc định
    st.session_state.setdefault("raw", SAMPLES["SQLi cơ bản"])

    # Các chức năng hỗ trợ nhập liệu
    def clear_input():
        st.session_state["raw"] = ""

    def reset_input():
        st.session_state["raw"] = SAMPLES["SQLi cơ bản"]

    st.markdown("#### Dữ liệu đầu vào")

    with st.container(horizontal=True, gap="small"):
        st.button(
            "Xóa nội dung",
            on_click=clear_input,
            key="clear_input",
        )

        st.button(
            "Khôi phục mẫu",
            on_click=reset_input,
            key="reset_input",
        )

    # Khung nhập HTTP request
    raw = st.text_area(
        "HTTP Request / Payload",
        key="raw",
        height=180,
        placeholder="Dán HTTP request hoặc dữ liệu cần phân tích...",
        label_visibility="collapsed",
    )

    # Thống kê dữ liệu đầu vào
    char_count = len(raw)
    line_count = raw.count("\n") + 1 if raw else 0

    st.caption(
        f"Số ký tự: {char_count:,}  •  "
        f"Số dòng: {line_count}"
    )

    if not raw.strip():
        st.info("Nhập dữ liệu hoặc chọn một mẫu để bắt đầu phân tích.")
    if raw.strip():
                # Tính điểm và phân loại
        score = float(det.score([raw])[0])
        label, kind = level(score, thr)
        pct = round(score * 100)

        # Xác định mức cảnh báo
        risk_levels = {
            "ok": "Bình thường",
            "warn": "Trung bình",
            "bad": "Cao",
        }

        risk_level = risk_levels[kind]

        # Khu vực kết quả phân tích
        st.markdown("### Kết quả phân tích")

        col1, col2, col3 = st.columns(3)

        with col1:
            st.metric(
                label="Điểm nghi ngờ",
                value=f"{pct}%",
                help="Điểm nghi ngờ do bộ phát hiện trả về.",
            )

        with col2:
            st.metric(
                label="Ngưỡng cảnh báo",
                value=format_threshold(thr),
                help="Ngưỡng đang được sử dụng để phân loại.",
            )

        with col3:
            st.metric(
                label="Mức cảnh báo",
                value=risk_level,
                help="Mức cảnh báo dựa trên điểm và ngưỡng.",
            )

        # Thanh biểu diễn điểm nghi ngờ
        st.progress(min(max(score, 0.0), 1.0))

        # Hiển thị kết luận theo mức cảnh báo
        if kind == "bad":
            st.error(
                "**Cảnh báo cao** — Phát hiện dấu hiệu "
                "SQL Injection đáng nghi trong yêu cầu.",
                icon="🚨",
            )

        elif kind == "warn":
            st.warning(
                "**Cảnh báo trung bình** — Yêu cầu có "
                "dấu hiệu bất thường, cần kiểm tra thêm.",
                icon="⚠️",
            )

        else:
            st.success(
                "**Bình thường** — Điểm nghi ngờ "
                "thấp hơn ngưỡng cảnh báo.",
                icon="✅",
            )
                # Phân tích và đánh dấu dữ liệu
        html_text, layers = highlight_html(raw)

        st.divider()
        st.markdown("#### Phân tích chi tiết")

        if layers > 0:
            st.caption(f"Đã giải mã {layers} lớp mã hóa")
        else:
            st.caption("Dữ liệu không cần giải mã")

        # Khung hiển thị kết quả
        st.markdown(
            f"""
            <div style="
                background: rgba(128,128,128,0.07);
                border: 1px solid rgba(128,128,128,0.25);
                border-radius: 12px;
                padding: 18px;
                font-family: Consolas, monospace;
                font-size: 15px;
                line-height: 1.8;
                white-space: pre-wrap;
                overflow-wrap: anywhere;
            ">{html_text}</div>
            """,
            unsafe_allow_html=True,
        )

        # Chú thích màu sắc
        st.markdown(
            """
            <div style="
                display: flex;
                flex-wrap: wrap;
                gap: 18px;
                font-size: 13px;
                margin-top: 8px;
            ">
                <span>
                    <span style="color:#FF7875;">■</span>
                    Dấu hiệu tấn công
                </span>
                <span>
                    <span style="color:#E5AD22;">■</span>
                    Ký tự hoặc từ khóa cần chú ý
                </span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        sig = signals(raw)
        st.markdown("**Dấu hiệu phát hiện**")
        if sig:
            st.table(pd.DataFrame(sig).rename(columns={"signal": "Dấu hiệu", "value": "Số lần"}))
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
        try:
            reqs = read_requests(st.session_state["log_text"], st.session_state["log_name"])[:500]
        except ValueError as exc:
            st.error(str(exc))
            st.stop()
        if not reqs:
            st.info("File không có request để kiểm tra.")
            st.stop()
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
