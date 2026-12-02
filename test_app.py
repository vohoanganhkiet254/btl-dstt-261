from streamlit.testing.v1 import AppTest
app = AppTest.from_file('app.py', default_timeout=60).run()
assert not app.exception, app.exception
buttons = [b for b in app.button if b.label == 'Analyze & process']
assert buttons, 'Missing analyze button; data load may have failed'
buttons[0].click().run(timeout=60)
assert not app.exception, app.exception
assert len(app.metric) >= 4
print('Streamlit UI smoke check passed.')
