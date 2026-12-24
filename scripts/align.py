"""Register publication metadata locally, then build the same site as GitHub Pages."""
import argparse
import codecs
from contextlib import contextmanager
from datetime import datetime
import os
from pathlib import Path
import shutil
import sys
import tempfile

sys.dont_write_bytecode = True
from build import E, ROOT, SITE, TZ, Scan, build, discover


def offset(text, position):
    """Convert an HTMLParser (1-based line, 0-based column) to an exact source offset."""
    line, column = position
    start = 0
    for _ in range(line - 1):
        start = text.index('\n', start) + 1
    return start + column


LABELS = {
    'author': '作者',
    'copyright': '仅限作者享有权利的原创部分',
    'blog:license': '作品许可，独立授权请另附许可全文',
    'description': '列表简介，留空沿用栏目默认规则',
    'blog:cover': '封面路径，留空自动选择，none 隐藏',
    'blog:slug': '固定链接标识，发布后请保留',
    'blog:published': '首次发布时间，决定列表排序',
    'blog:updated': '最后更新时间，由 --update 登记',
}


class Layout(Scan):
    """Locate omitted document tags without serializing the page."""
    head_tags = {'base', 'basefont', 'bgsound', 'link', 'meta', 'title', 'style',
                 'script', 'noscript', 'noframes', 'template'}

    def __init__(self, text):
        self.first = self.end_head = self.content = self.end_body = self.end_html = None
        self.title_end = None
        self.body = False
        super().__init__(text)

    def handle_starttag(self, tag, attrs):
        if not self.skip and not self.in_title and tag != 'html':
            self.first = self.first or self.getpos()
            if self.end_head or tag not in self.head_tags | {'head'}:
                self.content = self.content or self.getpos()
            if tag == 'body':
                self.body = True
        super().handle_starttag(tag, attrs)

    def handle_data(self, data):
        if not self.skip and not self.in_title and data.strip():
            self.content = self.content or self.getpos()
        super().handle_data(data)

    def handle_endtag(self, tag):
        if tag == 'title' and self.in_title and not self.skip:
            self.title_end = self.getpos()
        if not self.skip and not self.in_title:
            if tag == 'head':
                self.end_head = self.getpos()
            elif tag == 'body':
                self.end_body = self.getpos()
            elif tag == 'html':
                self.end_html = self.getpos()
        super().handle_endtag(tag)


def edit_head(entry, changes):
    raw = entry['raw']
    text = raw.decode('utf-8-sig')
    layout = Layout(text)
    # Insert at original source offsets, from right to left. Never rewrite CSS or JS.
    end = offset(text, layout.end_html) if layout.end_html else len(text)
    start = offset(text, layout.content or layout.end_body) if layout.content or layout.end_body else end
    if (not layout.first or layout.skip or layout.in_title or start > end
            or (layout.end_head and offset(text, layout.end_head) >= start)
            or (layout.head_start and layout.head_start != layout.first)):
        raise ValueError(f"{entry['source']}: 无法安全确定 head 和 body 边界，请手动补全")
    if not layout.end_body:
        text = text[:end] + '</body>' + text[end:]
    middle = ('' if layout.end_head else '</head>') + ('' if layout.body else '<body>')
    text = text[:start] + middle + text[start:]
    if not layout.head_start:
        first = offset(text, layout.first)
        text = text[:first] + '<head>' + text[first:]
    scan = Scan(text)
    if (not scan.head_end or scan.title != layout.title or scan.meta != layout.meta
            or any(pos >= scan.head_end for items in scan.locations.values() for pos, _ in items)):
        raise ValueError(f"{entry['source']}: 请检查标题与元数据是否在 head 内")
    newline = '\r\n' if '\r\n' in text else '\n'
    replacements = []
    additions = []
    def label(end, description):
        note = f'<!-- {description} -->'
        if not text.startswith(' ' + note, end):
            replacements.append((end, end, ' ' + note))

    # Only annotate on initial registration, never sweep already published files.
    registering = 'blog:slug' in changes or 'blog:published' in changes
    if registering and layout.title_end:
        end = layout.title_end
        original = raw.decode('utf-8-sig')
        title_end = original.index('>', offset(original, end)) + 1
        label(title_end + (0 if layout.head_start else len('<head>')), '列表标题和浏览器标签页标题')
    for name, description in LABELS.items():
        if name not in changes and (not registering or name in ('author', 'copyright', 'blog:license')):
            continue
        if name not in changes and name not in scan.locations and name not in ('description', 'blog:cover'):
            continue
        tag = f'<meta name="{name}" content="{E(changes.get(name, ""))}">'
        if name in scan.locations:
            position, original = scan.locations[name][0]
            if not scan.head_start < position < scan.head_end:
                raise ValueError(f"{entry['source']}: {name} 应位于 head 内")
            start = offset(text, position)
            end = start + len(original)
            if name in changes:
                replacements.append((start, end, tag))
            label(end, description)
        else:
            additions.append(f'  {tag} <!-- {description} -->')
    if additions:
        end = offset(text, scan.head_end)
        line_start = text.rfind('\n', 0, end) + 1
        if not text[line_start:end].strip():
            end = line_start
        else:
            additions.insert(0, '')
        replacements.insert(0, (end, end, newline.join(additions) + newline))
    for start, end, replacement in sorted(replacements, key=lambda edit: edit[:2], reverse=True):
        text = text[:start] + replacement + text[end:]
    return text.encode('utf-8-sig' if raw.startswith(codecs.BOM_UTF8) else 'utf-8')


def plan(entries, update, now):
    if update:
        entries = [n for n in entries if n['slug'] == update]
        if not entries or entries[0]['legacy']:
            raise ValueError(f'找不到可登记更新的非历史文章: {update}')
    changes = {}
    for entry in entries:
        if entry['legacy']:
            continue
        path = entry['source']
        scan = entry['scan']
        if not ''.join(scan.title).strip():
            raise ValueError(f'{path}: 请填写 <head> 内的 <title>')
        for field in ('blog:slug', 'blog:published', 'blog:date', 'blog:updated'):
            if len(scan.locations.get(field, [])) > 1:
                raise ValueError(f'{path}: 重复的 {field}，请保留一个值')
        fields = {}
        if not scan.meta.get('blog:slug', '').strip():
            fields['blog:slug'] = entry['slug']
            if not entry['slug'].isascii():
                print(f"{path.relative_to(ROOT)}: 默认链接为 {entry['route']}，如需英文短链接，请在首次发布前填写 blog:slug。")
        if not scan.meta.get('blog:published', '').strip():
            fields['blog:published'] = entry['published'] or now
        # Apply the site's default only on first registration, never on a date-only update.
        meta = scan.meta
        owner = SITE['author']
        if (fields and not update and not scan.has_license_link
                and not any(k in meta for k in ('copyright', 'rights', 'license', 'blog:license', 'dc.rights'))
                and meta.get('author', owner).strip() == owner
                and len(scan.locations.get('author', [])) <= 1):
            year = (entry['published'] or now)[:4]
            if 'author' not in meta:
                fields['author'] = owner
            fields['copyright'] = f'Copyright © {year} {owner}. All rights reserved for original contributions.'
            fields['blog:license'] = 'all-rights-reserved'
        if update and entry['updated'] != now:
            fields['blog:updated'] = now
        if fields:
            changes[path] = entry['raw'], edit_head(entry, fields)
            print(path.relative_to(ROOT), ' '.join(f'{k}={v}' for k, v in fields.items()))
    return changes


def replace_if_unchanged(path, expected, data):
    with tempfile.NamedTemporaryFile(dir=path.parent, prefix='.align-', delete=False) as temp:
        temp_path = Path(temp.name)
    try:
        temp_path.write_bytes(data)
        shutil.copymode(path, temp_path)
        if path.read_bytes() != expected:
            raise RuntimeError(f'{path} 已被其他程序修改，请重新运行')
        os.replace(temp_path, path)
    finally:
        temp_path.unlink(missing_ok=True)


@contextmanager
def apply_changes(changes):
    written = []
    try:
        for path, (before, after) in changes.items():
            replace_if_unchanged(path, before, after)
            written.append(path)
        yield
    except BaseException:
        for path in reversed(written):
            before, after = changes[path]
            try:
                replace_if_unchanged(path, after, before)
            except (OSError, RuntimeError) as exc:
                print(f'回退失败: {exc}', file=sys.stderr)
        raise


def main():
    parser = argparse.ArgumentParser(description='登记新稿首发日期与固定链接，然后本地构建。')
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--check', action='store_true', help='只读检查，存在待对齐文件时返回 1')
    mode.add_argument('--update', metavar='SLUG', help='仅为指定文章登记更新时间')
    args = parser.parse_args()
    entries = discover(aligning=True)
    now = datetime.now(TZ).isoformat(timespec='seconds')
    changes = plan(entries, args.update, now)
    print(f'共 {len(entries)} 篇，待对齐 {len(changes)} 个文件。')
    del entries
    if args.check:
        return int(bool(changes))
    with apply_changes(changes):
        build()
    print('预览命令: python -m http.server 8000 --bind 127.0.0.1 --directory dist')
    return 0


if __name__ == '__main__':
    try:
        sys.exit(main())
    except (OSError, ValueError, RuntimeError) as error:
        print(f'对齐失败: {error}', file=sys.stderr)
        sys.exit(2)
