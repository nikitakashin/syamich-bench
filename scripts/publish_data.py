"""Publish the same snapshot as Markdown and a schema.org list in the page."""
import argparse
import json
from pathlib import Path
from urllib.parse import urljoin

SITE = Path(__file__).resolve().parents[1]
URL = 'https://nikitakashin.github.io/syamich-bench/'
TASKS = {'пальцы': 'Пальцы', 'портрет': 'Портрет', 'заставка': 'Заставка', '3d-сцена': '3D-город'}


def number(value, digits=1):
    return '—' if value is None else f'{value:.{digits}f}'.replace('.', ',')


def publish(snapshot, check=False):
    models = snapshot['models']
    lines = [
        '# Сямыч Бенч — рейтинг ИИ-моделей', '',
        f'[Рейтинг в браузере]({URL}) · [Данные JSON]({URL}data/results.json) · [Сямыч](https://nikitakashin.github.io/)', '',
        f'Результаты на {snapshot["updated"]}. Моделей в таблице — {len(models)}.', '',
        'Сямыч проверяет, как модели считают пальцы на фото, рисуют пиксельный портрет, '
        'пишут HTML-заставку и собирают ночной 3D-город на Three.js.', '',
        'Итог из 100 баллов = 7 × качество + 3 × эффективность. Качество — среднее четырёх оценок из 10. '
        'В эффективности учитываются цена (50%), время (30%) и выходные токены (20%) относительно Claude Opus 5.5. '
        'Цена в долларах США за все зачётные ответы включает оценки по тарифу API. Знак ≈ отмечает предполагаемый тариф.', '',
        '| Модель | Итог | Качество | Цена, USD | Пальцы | Портрет | Заставка | 3D-город |',
        '|---|---:|---:|---:|---:|---:|---:|---:|',
    ]
    items = []
    works = []
    for position, m in enumerate(models, 1):
        name = m['name']
        total = number(m['total']) if m['complete'] else 'В процессе'
        price = ('≈ ' if m.get('assumed_usd_per_million') else '') + number(m['price'], 2)
        cells = [name, total, number(m['quality'], 2), price] + [number(m['tasks'].get(t)) for t in TASKS]
        lines.append('| ' + ' | '.join(cells) + ' |')
        items.append({'@type': 'ListItem', 'position': position, 'name': name,
                      'description': f'Итог — {total}. Цена API в USD — {price}.'})
        links, notes = [], []
        for key, work in m['works'].items():
            links.append(f'[{TASKS[key]}]({urljoin(URL, work["url"])})')
            if 'fixed_url' in work:
                links.append(f'[Исправленная версия]({urljoin(URL, work["fixed_url"])})')
            if work.get('note'):
                notes.append(work['note'])
        if links:
            works.append(f'- **{name}** — ' + ' · '.join(links) + (' ' + ' '.join(notes) if notes else ''))
        if old := m.get('previous_run'):
            archive = ' · '.join(f'[{TASKS[t]}]({urljoin(URL, w["url"])})' for t,w in old['works'].items())
            works.append(f'  - В рейтинге учтён повтор через Antigravity High. Первый прогон через OpenRouter '
                         f'({old["last"]}) набрал {number(old["total"])} балла. {archive}')
    lines.extend(['', '## Работы моделей', '', *works, '', f'[Как считаются баллы]({URL}#method) · '
                  '[Локальные нейросети](https://nikitakashin.github.io/neuro-patrouille/index.md)'])
    schema = {'@context': 'https://schema.org', '@type': 'ItemList', '@id': URL + '#items',
              'name': 'Рейтинг ИИ-моделей', 'numberOfItems': len(items), 'itemListElement': items}
    jsonld = json.dumps(schema, ensure_ascii=False, indent=2).replace('<', r'\u003c')
    start = '<script type="application/ld+json" id="items-json">'
    before, tail = (SITE / 'index.html').read_text(encoding='utf-8').split(start)
    after = tail.split('</script>', 1)[1]
    html = before + start + '\n' + jsonld + '\n</script>' + after
    for file, content in [('index.md', '\n'.join(lines) + '\n'), ('index.html', html)]:
        target = SITE / file
        if check:
            if not target.exists() or target.read_text(encoding='utf-8') != content:
                raise SystemExit(f'Обновите {file} через python3 scripts/publish_data.py')
        else:
            target.write_text(content, encoding='utf-8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    publish(json.loads((SITE / 'data/results.json').read_text(encoding='utf-8')), parser.parse_args().check)
