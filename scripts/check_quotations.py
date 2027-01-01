"""Every Bible quotation of the scenes, the Scroll Rooms, the title screen and the README, letter for letter against its verse.

python3 scripts/check_quotations.py            stops with a list when something differs (npm run build runs it first)

scripts/quotations.json holds the whole verses ("verses", by version), which words are quoted from which verses ("quoted"), and
the words in single quotes that are not quotations of a verse ("other"). To add a quotation, copy it from the text of the
version and add it there. Three dots stand for words left out. Only the kind of quotation mark may differ from the text.

A line of a scene says itself where its words come from: source: 'John 3:3 (BSB)' has to be the words of the verse, with or
without the "Jesus replied" between them; source: 'retold from John 21:17' marks words that are not. Every line of Jesus has one, also where He is still called the Stranger."""
import glob, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
IN_QUOTES = re.compile(r"(?<!\w)'((?:[^']|'(?=\w))+)'(?!\w)")


def read(path):
    with open(os.path.join(ROOT, path), encoding='utf8') as f:
        return f.read()


def plain(s):
    s = s.replace('\u2018', "'").replace('\u2019', "'").replace('\u201c', '"').replace('\u201d', '"')
    return re.sub(r'\s+', ' ', s).strip()


def whole(words, verse, at):
    """The place of whole words, so that "go" is not found in "got"."""
    return re.compile(r'(?<!\w)' + re.escape(words) + r'(?!\w)').search(verse, at)


def same_words(words, verse):
    """Each part between three dots stands in the verses, in this order. The quotation may end where the verse goes on."""
    at = 0
    for part in re.split(r'\s*\.\.\.\s*', plain(words)):
        found = whole(part, verse, at) or (part[-1:] in '.,?!' and whole(part[:-1], verse, at))
        if not found:
            return False
        at = found.end()
    return True


JESUS = ('Jesus', 'Stranger')   # He is not recognized at first at the tomb and on the road to Emmaus
LINE = re.compile(r"""speaker:\s*'(?P<who>[^']*)',\s*text:\s*(?P<text>'(?:[^'\\]|\\.)*'|"(?:[^"\\]|\\.)*"|`[^`]*`),?(?P<rest>[^}]*)\}""")
CARD = re.compile(r"""showScriptureCard\((?P<text>'(?:[^'\\]|\\.)*'), '(?P<source>[^']*)'\)""")
SOURCE = re.compile(r"(\w[\w ]*?) (\d+):(\d+)(?:-(\d+))? \((\w+)\)$")


def speech(verse):
    """What is said in a verse, without "Jesus replied". A verse in the middle of a speech has no mark of its own."""
    first = re.search('[\u201c\u201d]', verse)
    if not first or first[0] == '\u201d':
        verse = '\u201c' + verse
    return ' '.join(x.strip() for x in re.findall('\u201c([^\u201c\u201d]*)', verse))


def scene_problems(where, source, words, who, data):
    if not source:
        return ['%s: words of Jesus without a source: %s' % (where, words)] if who in JESUS else []
    if re.match(r'retold from \w[\w ]* \d+:[\d-]+$', source):
        return []
    m = SOURCE.match(source)
    if not m:
        return ['%s: a source is "John 3:3 (BSB)" or "retold from John 3:3", not %s' % (where, source)]
    book, chapter, first, last, version = m.groups()
    refs = ['%s %s:%d' % (book, chapter, v) for v in range(int(first), int(last or first) + 1)]
    missing = [r for r in refs if r not in data['verses'].get(version, {})]
    if missing:
        return ['%s: not in scripts/quotations.json: %s (%s)' % (where, ', '.join(missing), version)]
    verse = ' '.join(data['verses'][version][r] for r in refs)
    verse = plain(speech(verse) if words.startswith('"') else verse)   # words in quotation marks have to be said, not told
    words = plain(words).strip('"')
    forms = [words, words[:1].lower() + words[1:]]   # a quotation may begin in the middle of a sentence
    if any(same_words(w, verse) for w in forms):
        return []
    return ['%s: not the words of %s: %s' % (where, source, words)]


def scenes(data):
    out, count = [], 0
    for path in sorted(glob.glob(os.path.join(ROOT, 'src', 'scenes', '**', '*.ts'), recursive=True)):
        text, name = read(path), os.path.basename(path)
        found = [(m, m['who'], re.search(r"source: '([^']*)'", m['rest'])) for m in LINE.finditer(text)]
        found = [(m, who, s and s[1]) for m, who, s in found] + [(m, '', m['source']) for m in CARD.finditer(text)]
        if text.count('source: ') != sum(1 for _, who, s in found if who and s):
            out.append('%s: a line with a source that this check cannot read' % name)
        if len(re.findall(r'''speaker: *['"](?:%s)['"]''' % '|'.join(JESUS), text)) != sum(1 for _, who, _ in found if who in JESUS):
            out.append('%s: a line of Jesus that this check cannot read' % name)
        for m, who, source in found:
            words = re.sub(r'\\(.)', r'\1', m['text'][1:-1])
            count += bool(source and not source.startswith('retold'))
            out += scene_problems('%s:%d' % (name, text.count('\n', 0, m.start()) + 1), source, words, who, data)
    return out, count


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
    more, lines = scenes(data)
    found += more
    for p in found:
        print(p)
    print('check_quotations: %s' % ('%d problems' % len(found) if found else '%d quotations and %d lines of the scenes ok' % (len(data['quoted']), lines)))
    return 1 if found else 0


if __name__ == '__main__':
    sys.exit(main())
