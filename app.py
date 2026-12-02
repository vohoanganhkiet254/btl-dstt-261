from pathlib import Path
import time
import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import ecg

st.set_page_config(page_title='CardioSVD · ECG Lab', page_icon='🫀', layout='wide')
st.markdown('<style>' + Path('index.css').read_text(encoding='utf-8') + '</style>', unsafe_allow_html=True)
st.markdown('<div class="hero"><div class="eyebrow">SMART HEALTHCARE · LINEAR ALGEBRA LAB</div><h1>CardioSVD</h1><p>Denoise · Compress · Explore heartbeat structure with SVD</p></div>', unsafe_allow_html=True)
st.caption('Educational project. Not for diagnosis or treatment decisions.')


def error_message(error):
    messages = {
        'ECG phải có 4–7200 mẫu số hữu hạn.': 'ECG must contain 4–7200 finite numeric samples.',
        'Cửa sổ Hankel không hợp lệ (tối đa 512).': 'Invalid Hankel window (maximum 512).',
        'Hạng phải nằm trong giới hạn ma trận.': 'Rank must be within the matrix limits.',
        'Ngưỡng năng lượng không hợp lệ.': 'Invalid energy threshold.',
        'Không thể đặt SNR cho tín hiệu toàn số 0.': 'Cannot set SNR for an all-zero signal.',
        'Kích thước khối không hợp lệ.': 'Invalid block size.',
        'Tần số lấy mẫu phải dương.': 'Sampling frequency must be positive.',
        'File quá lớn (tối đa 10 MB).': 'File is too large (maximum 10 MB).',
        'File NPZ không hợp lệ hoặc quá lớn sau giải nén.': 'Invalid NPZ file or decompressed size is too large.',
        'File nhân tử SVD không hợp lệ.': 'Invalid SVD factor file.',
    }
    return messages.get(str(error), str(error))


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
    fig.update_layout(title=title, template='plotly_dark', height=370, paper_bgcolor='rgba(0,0,0,0)', plot_bgcolor='rgba(0,0,0,0)', xaxis_title='Time (s)', yaxis_title='Amplitude (input units)', legend=dict(orientation='h'), margin=dict(l=20,r=20,t=55,b=35))
    st.plotly_chart(fig, width='stretch')


with st.sidebar:
    st.header('01 / Data')
    source = st.radio('ECG source', ['MIT-BIH · PhysioNet', 'Your CSV'])
    try:
        if source.startswith('MIT'):
            record = st.selectbox('Record · channel 0', ['100', '101', '103'])
            with st.spinner('Loading ECG from cache or PhysioNet…'):
                raw, fs = load_sample(record)
            st.caption('360 Hz · mV · First 20 seconds. Internet is required for the initial download; subsequent runs use the disk cache.')
        else:
            uploaded = st.file_uploader('CSV with headers; select the ECG column', type=['csv'])
            fs = st.number_input('Sampling frequency (Hz)', 1.0, 10000.0, 360.0)
            if uploaded is None:
                st.info('Upload a CSV file to get started.')
                st.stop()
            if uploaded.size > 5_000_000:
                raise ValueError('CSV files must not exceed 5 MB.')
            frame = pd.read_csv(uploaded, nrows=7201)
            column = st.selectbox('Signal column', frame.columns)
            raw = pd.to_numeric(frame[column], errors='raise').to_numpy(dtype=float)
            if len(raw) > 7200:
                raise ValueError('CSV files must not exceed 7200 samples. Trim the signal before uploading.')
        raw = ecg.signal(raw)
    except Exception as error:
        st.error(f'Unable to read ECG: {error_message(error)}')
        st.info('Check your Internet connection or use a local CSV file. Do not substitute synthetic data for real data.')
        st.stop()
    max_seconds = len(raw) / fs
    duration = st.number_input('Segment duration (s)', min_value=4 / fs, max_value=max_seconds, value=min(10.0, max_seconds), step=0.1)
    max_start = max(0.0, max_seconds - duration)
    start = st.number_input('Start time (s)', min_value=0.0, max_value=max_start, value=0.0, step=0.1)
    x = raw[int(start * fs):int(start * fs) + max(4, int(duration * fs))]
    st.header('02 / Noise simulation')
    noisy_mode = st.checkbox('Add Gaussian noise', value=True)
    snr = st.slider('Input SNR (dB)', -5, 30, 10, disabled=not noisy_mode)
    seed = st.number_input('Seed', 0, 100000, 42)
    st.caption('Without added noise: compare changes only; real denoising quality cannot be inferred.')

try:
    y = ecg.add_noise(x, snr, seed) if noisy_mode else x.copy()
except ValueError as error:
    st.error(error_message(error))
    st.stop()

left, right = st.columns([2, 1])
with left:
    length = st.slider('Hankel window L', 2, min(256, len(x) - 1), min(100, len(x) - 1))
with right:
    threshold = st.selectbox('Suggested energy', [0.95, 0.98, 0.99], index=1)
with st.spinner('Decomposing the Hankel matrix…'):
    u, s, vt = decompose(y, length)
suggested = ecg.energy_rank(s, threshold)
st.caption(f'Hankel {u.shape[0]} × {vt.shape[1]} · Suggested rank {suggested}. Energy thresholds do not guarantee optimal denoising.')
rank = st.slider('Denoising rank r', 1, len(s), min(suggested, len(s)))
a, b = st.columns(2)
block = a.slider('Compression block size B', 2, min(512, len(x)), min(128, len(x)))
max_rank = min(block, (len(x) + block - 1) // block)
q = b.slider('Compression rank q', 1, max_rank, min(4, max_rank))

if st.button('Analyze & process', type='primary', width='stretch'):
    with st.spinner('Reconstructing ECG and compressing data…'):
        begin = time.perf_counter()
        filtered = ecg.diagonal_average(ecg.reconstruct(u, s, vt, rank))
        restored, packed, original = ecg.compress(filtered, block, q, fs)
        st.session_state['result'] = dict(x=x, y=y, filtered=filtered, restored=restored, packed=packed, original=original, fs=fs, s=s, rank=rank, length=length, block=block, q=q, noisy=noisy_mode, snr=snr, seed=seed, elapsed=time.perf_counter()-begin)

result = st.session_state.get('result')
if result:
    st.caption('Results from the most recent run. After changing parameters or data, click Analyze & process to update.')
    r = result
    cr = len(r['original']) / len(r['packed'])
    cols = st.columns(4)
    cols[0].metric('Samples', len(r['x']))
    cols[1].metric('Denoising / compression rank', f"{r['rank']} / {r['q']}")
    cols[2].metric('File compression ratio CR', f'{cr:.2f}×')
    cols[3].metric('Reconstruction + compression', f"{r['elapsed']:.3f} s")
    if cr <= 1:
        st.warning('The factor file is as large as or larger than the reference file. This configuration does not reduce file size.')
    tab1, tab2, tab3, tab4 = st.tabs(['Signals', 'SVD spectrum', 'Metrics & export', 'Theory'])
    with tab1:
        chart({'Reference': r['x'], 'Input': r['y'], 'Filtered': r['filtered']}, r['fs'], 'Hankel-SVD denoising')
        chart({'Filtered': r['filtered'], 'Decoded': r['restored']}, r['fs'], 'Compression loss comparison')
        focus = st.slider('Zoom start time (s)', 0.0, max(0.01, (len(r['x'])-1)/r['fs']), 0.0)
        lo = int(focus * r['fs']); hi = min(len(r['x']), lo + int(r['fs']))
        chart({'Reference': r['x'][lo:hi], 'Filtered': r['filtered'][lo:hi]}, r['fs'], f'1 s window · starting at {focus:.2f} s (relative time axis)')
    with tab2:
        spectrum = go.Figure(go.Scatter(x=np.arange(1, len(r['s'])+1), y=r['s'], line_color='#62dfc2'))
        spectrum.update_layout(template='plotly_dark', xaxis_title='Component', yaxis_title='Singular value', title='Singular value spectrum')
        spectrum.add_vline(x=r['rank'], line_dash='dash', line_color='#f6b678')
        st.plotly_chart(spectrum, width='stretch')
        energy = np.cumsum(r['s']**2)
        st.line_chart(pd.DataFrame({'Cumulative energy': energy / energy[-1] if energy[-1] else energy}, index=np.arange(1,len(energy)+1)))
    with tab3:
        rows = [{'Giai đoạn': 'Nén so với sau lọc', **ecg.metrics(r['filtered'], r['restored'])}]
        if r['noisy']:
            rows = [{'Giai đoạn': label, **ecg.metrics(r['x'], value)} for label, value in [('Đầu vào',r['y']),('Sau lọc',r['filtered']),('Toàn pipeline',r['restored'])]] + rows
            delta = ecg.metrics(r['x'], r['filtered'])['SNR (dB)'] - ecg.metrics(r['x'],r['y'])['SNR (dB)']
            st.metric('Denoising ΔSNR', f'{delta:.2f} dB')
        else:
            st.info('No clean reference: denoising quality is not reported using SNR/PRD.')
        table = pd.DataFrame(rows)
        display_table = table.rename(columns={'Giai đoạn': 'Stage'}).replace({'Stage': {
            'Đầu vào': 'Input',
            'Sau lọc': 'After filtering',
            'Toàn pipeline': 'Full pipeline',
            'Nén so với sau lọc': 'Compression vs filtered',
        }})
        st.dataframe(display_table, hide_index=True, width='stretch')
        st.write(f"Reference file: {len(r['original']):,} bytes · Factor file: {len(r['packed']):,} bytes. Both use float64 and NPZ without ZIP compression, including metadata.")
        st.json({k:r[k] for k in ['fs','length','rank','block','q','noisy','snr','seed','elapsed']})
        csv = pd.DataFrame({'time_s':np.arange(len(r['x']))/r['fs'], 'input':r['y'], 'filtered':r['filtered'], 'restored':r['restored']}).to_csv(index=False)
        st.download_button('Download ECG results CSV', csv, 'ecg_result.csv', 'text/csv')
        st.download_button('Download SVD file', r['packed'], 'ecg_svd.npz')
        st.download_button('Download reference file', r['original'], 'ecg_original.npz')
        st.download_button('Download metrics table', table.to_csv(index=False), 'metrics.csv', 'text/csv')
    with tab4:
        st.latex(r'H_{i,j}=x_{i+j},\quad H=U\Sigma V^T,\quad H_r=U_r\Sigma_rV_r^T')
        st.write('Reconstruct ECG by averaging along anti-diagonals. The best rank-r approximation in the Frobenius norm does not guarantee the smallest ECG error after reconstruction.')
        st.latex(r'\|H-H_r\|_F^2=\sum_{i>r}\sigma_i^2')
        st.write('Compression: divide the signal into non-overlapping blocks, arrange them as columns, and store the SVD factors. Preserve the original length to remove padding during decompression.')
        st.latex(r'q(B+M+1)<BM')
        st.caption('Condition for reducing the number of stored elements, excluding metadata. PRD is computed without mean subtraction. The reference ECG may already contain noise; choosing r too small may remove QRS/ST details.')
else:
    st.info('Select data and parameters, then click Analyze & process to view the results.')

with st.expander('Decompress a saved SVD file'):
    packed_upload = st.file_uploader('NPZ file exported by this app', type=['npz'])
    if packed_upload is not None:
        try:
            decoded, decoded_fs = ecg.decompress(packed_upload.getvalue())
            chart({'Decoded ECG': decoded}, decoded_fs, 'ECG from the factor file')
            st.download_button('Download decoded CSV', pd.DataFrame({'ecg':decoded}).to_csv(index=False), 'decoded.csv', 'text/csv')
        except Exception as error:
            st.error(f'Unable to decompress: {error_message(error)}')
st.caption('Source: PhysioNet MIT-BIH Arrhythmia Database v1.0.0 · https://physionet.org/content/mitdb/1.0.0/')
