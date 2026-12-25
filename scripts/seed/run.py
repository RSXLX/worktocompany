"""按顺序执行演示数据脚本。

    python3 scripts/seed/run.py            # 全部
    python3 scripts/seed/run.py oa hrm     # 只跑指定模块，仍按编号顺序
    python3 scripts/seed/run.py --list     # 列出模块

模块是同目录下的 NN_名称.py，提供 run(ctx)。ctx.data 是本次执行共享的字典；
模块可能单独执行，所以不能依赖前一个模块往里放东西，要查就查数据库。
每个模块都可以重复执行。环境变量见 lib.py。
"""
import importlib.util
import pathlib
import re
import sys
import traceback
import types

HERE = pathlib.Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import lib  # noqa: E402


def modules():
    """[(名称, 路径)]，按编号排序。"""
    found = [(re.fullmatch(r'\d\d_(\w+)\.py', path.name), path) for path in sorted(HERE.glob('[0-9][0-9]_*.py'))]
    return [(match.group(1), path) for match, path in found if match]


def load(name, path):
    spec = importlib.util.spec_from_file_location(f'seed_{name}', path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def main(argv):
    available = modules()
    names = [name for name, _ in available]
    if '--list' in argv:
        print('\n'.join(f'{path.stem}' for _, path in available))
        return 0
    unknown = [name for name in argv if name not in names]
    if unknown:
        print(f'没有这些模块：{"、".join(unknown)}。可用：{"、".join(names)}')
        return 2

    lib.rows('SELECT 1')  # 数据库或后端不通时，先在这里报错
    lib.token('admin')
    ctx = types.SimpleNamespace(today=lib.today(), data={})
    try:
        for name, path in available:
            if argv and name not in argv:
                continue
            lib.set_module(name)
            lib.log('开始')
            load(name, path).run(ctx)
            lib.log('完成')
    except Exception:
        traceback.print_exc()
        lib.log('失败，后面的模块没有执行')
        return 1
    finally:
        lib.finish()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
