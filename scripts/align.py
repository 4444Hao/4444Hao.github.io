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
from build import E, ROOT, TZ, build, discover


def offset(text, position):
    """Convert an HTMLParser (1-based line, 0-based column) to an exact source offset."""
    line, column = position
    start = 0
    for _ in range(line - 1):
        start = text.index('\n', start) + 1
    return start + column


def edit_head(entry, changes):
    scan = entry['scan']
    if scan.head_end is None:
        raise ValueError(f"{entry['source']}: 请补全 <head> 和 </head> 后再对齐")
    raw = entry['raw']
    text = raw.decode('utf-8-sig')
    newline = '\r\n' if '\r\n' in text else '\n'
    replacements = []
    additions = []
    for name, value in changes.items():
        tag = f'<meta name="{name}" content="{E(value)}">'
        if name in scan.locations:
            position, original = scan.locations[name][0]
            if not scan.head_start < position < scan.head_end:
                raise ValueError(f"{entry['source']}: {name} 应位于 head 内")
            start = offset(text, position)
            replacements.append((start, start + len(original), tag))
        else:
            additions.append('  ' + tag)
    if additions:
        end = offset(text, scan.head_end)
        line_start = text.rfind('\n', 0, end) + 1
        if not text[line_start:end].strip():
            end = line_start
        else:
            additions.insert(0, '')
        replacements.append((end, end, newline.join(additions) + newline))
    for start, end, replacement in sorted(replacements, reverse=True):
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
        if not scan.meta.get('blog:published', '').strip():
            fields['blog:published'] = entry['published'] or now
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
