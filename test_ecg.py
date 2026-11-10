from io import BytesIO
import numpy as np
import ecg

x = np.sin(np.arange(100) * 0.15) + 0.2 * np.cos(np.arange(100) * 0.3)
h = ecg.hankel(x, 20)
assert np.allclose(ecg.diagonal_average(h), x)
u, s, vt = np.linalg.svd(h, full_matrices=False)
assert np.allclose(ecg.diagonal_average(ecg.reconstruct(u,s,vt,len(s))), x)
errors = [np.linalg.norm(h-ecg.reconstruct(u,s,vt,k)) for k in range(1,len(s)+1)]
assert np.all(np.diff(errors) <= 1e-10)
y = ecg.add_noise(x,10,42)
assert np.isclose(ecg.metrics(x,y)['SNR (dB)'],10)
assert np.array_equal(y,ecg.add_noise(x,10,42))
restored, payload, original = ecg.compress(x,16,7,360)
decoded, fs = ecg.decompress(payload)
assert len(decoded)==len(x) and fs==360
assert np.allclose(decoded,x) and np.allclose(decoded,restored)
assert np.allclose(ecg.diagonal_average(ecg.hankel(np.zeros(10),4)),0)
assert ecg.energy_rank(np.zeros(4),.98)==1
for invalid in ([1,2], [0,1,2,float('nan')]):
    try:
        ecg.signal(invalid)
    except ValueError:
        pass
    else:
        raise AssertionError('Invalid signal accepted')
try:
    ecg.reconstruct(u,s,vt,0)
except ValueError:
    pass
else:
    raise AssertionError('Invalid rank accepted')
print('All ECG checks passed.')
