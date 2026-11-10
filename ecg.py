from io import BytesIO
import numpy as np


def signal(x):
    x = np.asarray(x, dtype=float)
    if x.ndim != 1 or not 4 <= len(x) <= 7200 or not np.isfinite(x).all():
        raise ValueError('ECG phải có 4–7200 mẫu số hữu hạn.')
    return x


def hankel(x, length):
    x = signal(x)
    if not 2 <= length <= min(len(x) - 1, 512):
        raise ValueError('Cửa sổ Hankel không hợp lệ (tối đa 512).')
    return np.lib.stride_tricks.sliding_window_view(x, length).T.copy()


def diagonal_average(matrix):
    rows, cols = matrix.shape
    result = np.zeros(rows + cols - 1)
    counts = np.zeros_like(result)
    for i in range(rows):
        result[i:i + cols] += matrix[i]
        counts[i:i + cols] += 1
    return result / counts


def reconstruct(u, s, vt, rank):
    if not 1 <= rank <= len(s):
        raise ValueError('Hạng phải nằm trong giới hạn ma trận.')
    return (u[:, :rank] * s[:rank]) @ vt[:rank]


def energy_rank(s, threshold):
    if not 0 < threshold <= 1:
        raise ValueError('Ngưỡng năng lượng không hợp lệ.')
    energy = np.cumsum(s ** 2)
    return 1 if energy[-1] == 0 else min(len(s), int(np.searchsorted(energy / energy[-1], threshold)) + 1)


def add_noise(x, snr_db, seed):
    x = signal(x)
    power = np.mean(x ** 2)
    if power == 0:
        raise ValueError('Không thể đặt SNR cho tín hiệu toàn số 0.')
    noise = np.random.default_rng(seed).normal(size=len(x))
    return x + noise * np.sqrt(power / (10 ** (snr_db / 10) * np.mean(noise ** 2)))


def metrics(reference, estimate):
    error = np.asarray(reference) - np.asarray(estimate)
    p, e = float(np.sum(np.asarray(reference) ** 2)), float(np.sum(error ** 2))
    return {'RMSE': float(np.sqrt(np.mean(error ** 2))),
            'SNR (dB)': (float(10 * np.log10(p / e)) if p and e else (float('inf') if p else float('nan'))),
            'PRD (%)': float(100 * np.sqrt(e / p)) if p else float('nan')}


def block_matrix(x, block):
    x = signal(x)
    if not 2 <= block <= len(x):
        raise ValueError('Kích thước khối không hợp lệ.')
    return np.pad(x, (0, (-len(x)) % block)).reshape(-1, block).T


def archive(**arrays):
    buffer = BytesIO()
    np.savez(buffer, **arrays)
    return buffer.getvalue()


def compress(x, block, rank, fs):
    x = signal(x)
    if not np.isfinite(fs) or fs <= 0:
        raise ValueError('Tần số lấy mẫu phải dương.')
    u, s, vt = np.linalg.svd(block_matrix(x, block), full_matrices=False)
    reconstructed = reconstruct(u, s, vt, rank).T.ravel()[:len(x)]
    payload = archive(u=u[:, :rank], s=s[:rank], vt=vt[:rank], n=np.array(len(x)), fs=np.array(fs))
    original = archive(ecg=x, fs=np.array(fs))
    return reconstructed, payload, original


def decompress(payload):
    if len(payload) > 10_000_000:
        raise ValueError('File quá lớn (tối đa 10 MB).')
    import zipfile
    with zipfile.ZipFile(BytesIO(payload)) as zipped:
        members = zipped.infolist()
        if len(members) != 5 or sum(m.file_size for m in members) > 2_000_000:
            raise ValueError('File NPZ không hợp lệ hoặc quá lớn sau giải nén.')
    with np.load(BytesIO(payload), allow_pickle=False) as data:
        u, s, vt = data['u'], data['s'], data['vt']
        n, fs = int(data['n'].item()), float(data['fs'].item())
        if (u.ndim != 2 or s.ndim != 1 or vt.ndim != 2 or not 1 <= len(s) <= 512
                or u.shape[1] != len(s) or vt.shape[0] != len(s)
                or u.shape[0] > 7200 or vt.shape[1] > 7200
                or u.shape[0] * vt.shape[1] > 14400
                or not 4 <= n <= min(7200, u.shape[0] * vt.shape[1])
                or not np.isfinite(fs) or fs <= 0
                or not all(np.isfinite(a).all() for a in (u, s, vt))):
            raise ValueError('File nhân tử SVD không hợp lệ.')
        return signal(((u * s) @ vt).T.ravel()[:n]), fs
