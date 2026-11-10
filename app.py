from pathlib import Path
import time
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import ecg

st.set_page_config(page_title='CardioSVD · ECG Lab', page_icon='🫀', layout='wide')
st.markdown('<style>' + Path('index.css').read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
st.markdown('<div class="hero"><div class="eyebrow">SMART HEALTHCARE · LINEAR ALGEBRA LAB</div><h1>CardioSVD</h1><p>Lọc nhiễu · Nén tín hiệu · Khám phá cấu trúc nhịp tim bằng SVD</p></div>', unsafe_allow_html=True)
st.caption('Đồ án học tập. Không dùng để chẩn đoán hoặc quyết định điều trị.')


@st.cache_data(show_spinner=False)
def load_sample(record):
    import wfdb
    folder = Path('data')
    folder.mkdir(exist_ok=True)
    cached = folder / f'{record}.npz'
    if cached.exists():
        with np.load(cached, allow_pickle=False) as d:
            return d['x'], float(d['fs'])
    rec = wfdb.rdrecord(record, pn_dir='mitdb', sampfrom=0, sampto=7200, channels=[0])
    x = rec.p_signal[:, 0]
    np.savez(cached, x=x, fs=rec.fs)
    return x, float(rec.fs)


@st.cache_data(show_spinner=False, max_entries=4)
def decompose(x, length):
    return np.linalg.svd(ecg.hankel(x, length), full_matrices=False)


def chart(series, fs, title):
    fig = go.Figure()
    colors = ['#9aadc6', '#f6b678', '#5ee3c0', '#b99aff']
    for (label, values), color in zip(series.items(), colors):
        fig.add_trace(go.Scatter(x=np.arange(len(values)) / fs, y=values, name=label, line=dict(color=color, width=1.5)))
    fig.update_layout(title=title, template='plotly_dark', height=370, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', xaxis_title='Thời gian (s)', yaxis_title='Biên độ (đơn vị đầu vào)', legend=dict(orientation='h'), margin=dict(l=20,r=20,t=55,b=35))
    st.plotly_chart(fig, width='stretch')


with st.sidebar:
    st.header('01 / Dữ liệu')
    source = st.radio('Nguồn ECG', ['MIT-BIH · PhysioNet', 'CSV của bạn'])
    try:
        if source.startswith('MIT'):
            record = st.selectbox('Bản ghi · kênh 0', ['100', '101', '103'])
            with st.spinner('Đọc ECG từ bộ nhớ hoặc PhysioNet…'):
                raw, fs = load_sample(record)
            st.caption('360 Hz · mV · 20 giây đầu. Lần đầu cần Internet, sau đó dùng cache trên đĩa.')
        else:
            uploaded = st.file_uploader('CSV có tiêu đề; chọn cột ECG', type=['csv'])
            fs = st.number_input('Tần số lấy mẫu (Hz)', 1.0, 10000.0, 360.0)
            if uploaded is None:
                st.info('Tải CSV để bắt đầu.')
                st.stop()
            if uploaded.size > 5_000_000:
                raise ValueError('CSV tối đa 5 MB.')
            frame = pd.read_csv(uploaded, nrows=7201)
            column = st.selectbox('Cột tín hiệu', frame.columns)
            raw = pd.to_numeric(frame[column], errors='raise').to_numpy(dtype=float)
            if len(raw) > 7200:
                raise ValueError('CSV tối đa 7200 mẫu. Hãy cắt đoạn trước khi tải.')
        raw = ecg.signal(raw)
    except Exception as error:
        st.error(f'Không đọc được ECG: {error}')
        st.info('Kiểm tra Internet hoặc dùng CSV cục bộ. Không thay dữ liệu thật bằng dữ liệu giả.')
        st.stop()
    max_seconds = len(raw) / fs
    duration = st.number_input('Độ dài đoạn (s)', min_value=4 / fs, max_value=max_seconds, value=min(10.0, max_seconds), step=0.1)
    max_start = max(0.0, max_seconds - duration)
    start = st.number_input('Bắt đầu tại (s)', min_value=0.0, max_value=max_start, value=0.0, step=0.1)
    x = raw[int(start * fs):int(start * fs) + max(4, int(duration * fs))]
    st.header('02 / Mô phỏng nhiễu')
    noisy_mode = st.checkbox('Thêm nhiễu Gaussian', value=True)
    snr = st.slider('SNR đầu vào (dB)', -5, 30, 10, disabled=not noisy_mode)
    seed = st.number_input('Seed', 0, 100000, 42)
    st.caption('Không thêm nhiễu: chỉ so thay đổi, không suy ra chất lượng lọc thật.')

try:
    y = ecg.add_noise(x, snr, seed) if noisy_mode else x.copy()
except ValueError as error:
    st.error(str(error))
    st.stop()

left, right = st.columns([2, 1])
with left:
    length = st.slider('Cửa sổ Hankel L', 2, min(256, len(x) - 1), min(100, len(x) - 1))
with right:
    threshold = st.selectbox('Năng lượng gợi ý', [0.95, 0.98, 0.99], index=1)
with st.spinner('Phân rã ma trận Hankel…'):
    u, s, vt = decompose(y, length)
suggested = ecg.energy_rank(s, threshold)
st.caption(f'Hankel {u.shape[0]} × {vt.shape[1]} · Hạng gợi ý {suggested}. Ngưỡng năng lượng không bảo đảm lọc tốt nhất.')
rank = st.slider('Hạng lọc r', 1, len(s), min(suggested, len(s)))
a, b = st.columns(2)
block = a.slider('Kích thước khối nén B', 2, min(512, len(x)), min(128, len(x)))
max_rank = min(block, (len(x) + block - 1) // block)
q = b.slider('Hạng nén q', 1, max_rank, min(4, max_rank))

if st.button('Phân tích & xử lý', type='primary', width='stretch'):
    with st.spinner('Khôi phục ECG và nén dữ liệu…'):
        begin = time.perf_counter()
        filtered = ecg.diagonal_average(ecg.reconstruct(u, s, vt, rank))
        restored, packed, original = ecg.compress(filtered, block, q, fs)
        st.session_state['result'] = dict(x=x, y=y, filtered=filtered, restored=restored, packed=packed, original=original, fs=fs, s=s, rank=rank, length=length, block=block, q=q, noisy=noisy_mode, snr=snr, seed=seed, elapsed=time.perf_counter()-begin)

result = st.session_state.get('result')
if result:
    st.caption('Kết quả lần chạy gần nhất. Sau khi đổi tham số hoặc dữ liệu, bấm Phân tích & xử lý để cập nhật.')
    r = result
    cr = len(r['original']) / len(r['packed'])
    cols = st.columns(4)
    cols[0].metric('Số mẫu', len(r['x']))
    cols[1].metric('Hạng lọc / nén', f"{r['rank']} / {r['q']}")
    cols[2].metric('Tỉ lệ dung lượng CR', f'{cr:.2f}×')
    cols[3].metric('Khôi phục + nén', f"{r['elapsed']:.3f} s")
    if cr <= 1:
        st.warning('File nhân tử lớn hơn hoặc bằng file gốc. Cấu hình này chưa giảm dung lượng.')
    tab1, tab2, tab3, tab4 = st.tabs(['Tín hiệu', 'Phổ SVD', 'Chỉ số & xuất', 'Lý thuyết'])
    with tab1:
        chart({'Tham chiếu': r['x'], 'Đầu vào': r['y'], 'Sau lọc': r['filtered']}, r['fs'], 'Lọc nhiễu Hankel-SVD')
        chart({'Sau lọc': r['filtered'], 'Sau giải nén': r['restored']}, r['fs'], 'Kiểm tra mất mát khi nén')
        focus = st.slider('Phóng to từ giây', 0.0, max(0.01, (len(r['x'])-1)/r['fs']), 0.0)
        lo = int(focus * r['fs']); hi = min(len(r['x']), lo + int(r['fs']))
        chart({'Tham chiếu': r['x'][lo:hi], 'Sau lọc': r['filtered'][lo:hi]}, r['fs'], f'Cửa sổ 1 giây · bắt đầu {focus:.2f} s (trục thời gian tương đối)')
    with tab2:
        spectrum = go.Figure(go.Scatter(x=np.arange(1, len(r['s'])+1), y=r['s'], line_color='#62dfc2'))
        spectrum.update_layout(template='plotly_dark', xaxis_title='Thành phần', yaxis_title='Giá trị kỳ dị', title='Phổ giá trị kỳ dị')
        spectrum.add_vline(x=r['rank'], line_dash='dash', line_color='#f6b678')
        st.plotly_chart(spectrum, width='stretch')
        energy = np.cumsum(r['s']**2)
        st.line_chart(pd.DataFrame({'Năng lượng tích lũy': energy / energy[-1] if energy[-1] else energy}, index=np.arange(1,len(energy)+1)))
    with tab3:
        rows = [{'Giai đoạn': 'Nén so với sau lọc', **ecg.metrics(r['filtered'], r['restored'])}]
        if r['noisy']:
            rows = [{'Giai đoạn': label, **ecg.metrics(r['x'], value)} for label, value in [('Đầu vào',r['y']),('Sau lọc',r['filtered']),('Toàn pipeline',r['restored'])]] + rows
            delta = ecg.metrics(r['x'], r['filtered'])['SNR (dB)'] - ecg.metrics(r['x'],r['y'])['SNR (dB)']
            st.metric('ΔSNR lọc', f'{delta:.2f} dB')
        else:
            st.info('Không có tham chiếu sạch: không báo cáo chất lượng lọc bằng SNR/PRD.')
        table = pd.DataFrame(rows)
        st.dataframe(table, hide_index=True, width='stretch')
        st.write(f"File gốc: {len(r['original']):,} byte · File nhân tử: {len(r['packed']):,} byte. Cùng float64, NPZ không nén ZIP, tính metadata.")
        st.json({k:r[k] for k in ['fs','length','rank','block','q','noisy','snr','seed','elapsed']})
        csv = pd.DataFrame({'time_s':np.arange(len(r['x']))/r['fs'], 'input':r['y'], 'filtered':r['filtered'], 'restored':r['restored']}).to_csv(index=False)
        st.download_button('Tải ECG kết quả CSV', csv, 'ecg_result.csv', 'text/csv')
        st.download_button('Tải file SVD', r['packed'], 'ecg_svd.npz')
        st.download_button('Tải file gốc đối chiếu', r['original'], 'ecg_original.npz')
        st.download_button('Tải bảng chỉ số', table.to_csv(index=False), 'metrics.csv', 'text/csv')
    with tab4:
        st.latex(r'H_{i,j}=x_{i+j},\quad H=U\Sigma V^T,\quad H_r=U_r\Sigma_rV_r^T')
        st.write('Khôi phục ECG bằng trung bình đường chéo phụ. Xấp xỉ hạng r tốt nhất theo chuẩn Frobenius không bảo đảm sai số ECG nhỏ nhất sau khôi phục.')
        st.latex(r'\|H-H_r\|_F^2=\sum_{i>r}\sigma_i^2')
        st.write('Nén: chia tín hiệu thành khối không chồng lấp, xếp thành cột, lưu nhân tử SVD. Giữ chiều dài gốc để bỏ phần đệm khi giải nén.')
        st.latex(r'q(B+M+1)<BM')
        st.caption('Điều kiện giảm số phần tử, chưa tính metadata. PRD dùng chuẩn không trừ trung bình. ECG tham chiếu có thể vốn đã có nhiễu; r quá nhỏ có thể làm mất QRS/ST.')
else:
    st.info('Chọn dữ liệu và tham số, bấm Phân tích & xử lý để xem kết quả.')

with st.expander('Giải nén file SVD đã lưu'):
    packed_upload = st.file_uploader('File NPZ do ứng dụng xuất', type=['npz'])
    if packed_upload is not None:
        try:
            decoded, decoded_fs = ecg.decompress(packed_upload.getvalue())
            chart({'ECG giải nén': decoded}, decoded_fs, 'ECG từ file nhân tử')
            st.download_button('Tải CSV giải nén', pd.DataFrame({'ecg':decoded}).to_csv(index=False), 'decoded.csv', 'text/csv')
        except Exception as error:
            st.error(f'Không giải nén được: {error}')
st.caption('Nguồn: PhysioNet MIT-BIH Arrhythmia Database v1.0.0 · https://physionet.org/content/mitdb/1.0.0/')
