"""Every Bible quotation of the Scroll Rooms, the title screen and the README, letter for letter against its verse.

python3 scripts/check_quotations.py            stops with a list when something differs (npm run build runs it first)

scripts/quotations.json holds the whole verses ("verses", by version), which words are quoted from which verses ("quoted"), and
the words in single quotes that are not quotations of a verse ("other"). To add a quotation, copy it from the text of the
version and add it there. Three dots stand for words left out. Only the kind of quotation mark may differ from the text."""
import json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_QUOTES = re.compile(r"(?<!\w)'((?:[^']|'(?=\w))+)'(?!\w)")


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf8') as f:
        return f.read()


def plain(s):
    s = s.replace('\u2018', "'").replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
    return re.sub(r'\s+', ' ', s).strip()


def same_words(words, verse):
    """Each part between three dots stands in the verses, in this order. The quotation may end where the verse goes on."""
    at = 0
    for part in re.split(r'\s*\.\.\.\s*', plain(words)):
        found = verse.find(part, at)
        if found < 0 and part[-1:] in '.,?!':
            found = verse.find(part[:-1], at)
        if found < 0:
            return False
        at = found + len(part) - 1
    return True


def problems(cards, title, readme, data):
    out, used = [], set()
    listed = {q['words']: q for q in data['quoted']}
    for q in data['quoted']:
        verse = plain(' '.join(data['verses'][q['version']][ref] for ref in q['verses']))
        if not same_words(q['words'], verse):
            out.append('not the words of %s (%s): %s' % (', '.join(q['verses']), q['version'], q['words']))
    found = []
    for episode, entry in cards.items():
        for name, card in entry.items():
            if isinstance(card, dict):
                found += [('%s.%s' % (episode, name), w, card) for w in IN_QUOTES.findall(card['text'])]
    for where, words, card in found:
        used.add(words)
        if words in data['other']:
            continue
        if words not in listed:
            out.append('%s: not in scripts/quotations.json, or its words changed: %s' % (where, words))
        elif listed[words].get('cited', True) and '(%s)' % listed[words]['version'] not in card.get('reference', ''):
            out.append('%s: the reference line does not name the version (%s)' % (where, listed[words]['version']))
    for where, text in (('title screen', plain(title.replace('\\n', ' '))), ('README', plain(readme))):
        for q in data['quoted']:
            if q.get('on') == where:
                used.add(q['words'])
                if '"%s"' % q['words'] not in text or q['cite'] not in text:
                    out.append('%s: the quotation or its version changed: %s' % (where, q['words']))
    out += ['in scripts/quotations.json, but nowhere in the game: ' + w for w in [*listed, *data['other']] if w not in used]
    return out


def main():
    data = json.loads(read('scripts/quotations.json'))
    found = problems(json.loads(read('src/data/scrollRoom/otRoots.json')), read('src/scenes/TitleScene.ts'), read('README.md'), data)
    for p in found:
        print(p)
    print('check_quotations: %s' % ('%d problems' % len(found) if found else '%d quotations ok' % len(data['quoted'])))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
