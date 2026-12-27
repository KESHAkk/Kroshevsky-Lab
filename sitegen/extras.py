"""Static lab previews, the experiment directory and the activity log."""
from html import escape
from . import md

ICONS = {
    'graph': ['0100010','1010101','0101010','0010100','0100010'],
    'hash': ['0100100','1111110','0010010','0111111','0001001'],
    'memory': ['1111111','1001001','1111111','1001001','1111111'],
    'fractal': ['0001100','0111110','1111111','0111110','0001100'],
    'neural': ['1001000','0110100','0001011','0110100','1001000'],
    'numerical': ['0000011','0000100','1111111','0010000','1100000'],
}
LABELS = {'chat':'ENERGYTOOL', 'life':'GAME OF LIFE', 'queue':'KROW', 'sort':'SORT LAB'}
LABELS.update({k:k.upper()+' LAB' for k in ICONS})


def previews():
    return {name: '<svg class="pv" viewBox="0 0 180 60" aria-hidden="true"><g class="pv-on">' +
            ''.join(f'<rect x="{49+x*12}" y="{1+y*12}" width="10" height="10"/>' for y, line in enumerate(icon)
                    for x, bit in enumerate(line) if bit == '1') + '</g></svg>' for name, icon in ICONS.items()}


def block(c, name):
    title = {
        'graph': ('Граф по шагам', 'Step through the graph'),
        'numerical': ('Приближение к корню','Approaching a root'),
        'neural': ('Обучение на XOR','Learning XOR'),
        'hash': ('Метод цепочек','Separate chaining'),
        'memory': ('Жизнь одного блока','Lifetime of an allocation'),
        'fractal': ('Множество Мандельброта','The Mandelbrot set'),
    }.get(name, ('',''))[c.lang != 'ru']
    if name == 'chat':
        title = 'От вопроса до заявки' if c.lang == 'ru' else 'From question to lead'
    return f"""<section id="demo" class="demo lab-stack" data-demo="{name}" aria-labelledby="demo-label">
      <h2 id="demo-label">{title}</h2>
      <p data-demo-msg class="demo-msg" data-failed="{escape(c.t['demo_failed'])}">{escape(c.t['demo_loading'])}</p>
      <noscript>JavaScript</noscript></section>"""


def architecture(c):
    ru = c.lang == 'ru'
    labels = [
        ('Telegram Bot', 'Команды и уведомления' if ru else 'Commands and notifications'),
        ('Mini App', 'Запись и расписание' if ru else 'Sign-ups and schedule'),
        ('Node.js', 'Проверка прав и действия' if ru else 'Access and actions'),
        ('core.mjs', 'Правила и жеребьёвка' if ru else 'Rules and draw'),
        ('SQLite', 'Хранение состояния' if ru else 'State storage'),
    ]
    buttons = ''.join(f'<button class="btn" type="button" aria-pressed="false">{a}<small>{b}</small></button>' for a,b in labels)
    return f"""<section class="demo architecture" aria-labelledby="arch">
    <h2 id="arch">{'Как устроен Krow' if ru else 'Inside Krow'}</h2>
    <div class="arch-grid">{buttons}</div><output aria-live="polite"></output></section>
    <section class="demo" id="comparison" data-semester aria-labelledby="semester">
      <h2 id="semester">{'Одна группа, 16 практик' if ru else 'One group, 16 sessions'}</h2>
      <p>{'На все занятия приходят одни и те же студенты, все успевают ответить. У двух режимов одинаковые случайные числа для каждого студента на каждой неделе. Переносов нет.' if ru else 'The same students attend and get a turn every week. Both modes use identical random inputs per student and week. No carryovers.'}</p>
      <div class="lab-stack" data-compare></div>
      <p class="demo-msg">{'Повтор — доля тех, кто после последней трети снова попал в неё на следующей паре. μ — среднее место студента. σ — стандартное отклонение этих средних по группе. Чем меньше σ, тем ближе средние места. При нескольких семестрах метрики усредняются.' if ru else 'Repeat rate is the fraction of last-third placements followed by another one. μ is a student’s mean position. σ is the population standard deviation of those means. Smaller σ means closer averages. Results are averaged across semesters.'}</p>
    </section>"""
