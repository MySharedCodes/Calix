"""Read a single supported Chinese high-school problem and build a runnable notebook."""
from functools import lru_cache
from hashlib import file_digest
import json
import logging
from math import isclose, isfinite
import re
import unicodedata
from uuid import uuid4

from backend.components import ROOT
from backend.gaokao_decode import FAMILY, ROLES, constrained_points, plan
from backend.gaokao_scope import FAMILIES, quantities


class OutOfScope(ValueError):
    pass


class UncertainModel(ValueError):
    pass


class ModelUnavailable(RuntimeError):
    pass


MODELS = {'maggot': 'small', 'ant': 'base'}
MODEL_DIR = ROOT / 'high-school-exercises'
# Evidence checked after inference. A problem need not contain every stock phrase.
SIGNATURES = {
    'quadratic_vertex': (r'二次函数|抛物线|x²|x\^2', r'最大|最高|上端点|至多|最小的'),
    'cubic_tangent': (r'导数|导函数|切线|瞬时变化率|f[′\']', r'x³|x\^3|横坐标|f[′\']'),
    'arithmetic_sum': (r'等差|后项.{0,6}减.{0,6}前项|每(?:天|周|项).{0,30}(?:增加|递增|多)|上一轮.*加|下标.*加', r'求.*和|项(?:的)?和|合计|累计|相加|加起来|总和'),
    'geometric_term': (r'等比|公比|相邻两项.*除|每.*倍|逐次乘|每.*乘|上一层.*乘|aₖ₊₁\s*=', r'第\s*\d+\s*[项个天]|a_\s*\d+|序号|编号|位置'),
    'geometric_sum': (r'等比|公比|相邻两项.*除|每.*倍|逐次乘|每.*乘|上一层.*乘|aₖ₊₁\s*=', r'之和|总和|累加|加起来|相加|合计|累计|一共|[Ss]_\s*\d+'),
    'triangle_side': (r'三角形|∠|夹角|内角', r'边|距离|相距|多远|计算\s*[A-Z]{2}'),
    'circle_chord': (r'圆心|弦心|圆半径|圆的半径|圆的中心', r'弦|截出|交点|圆内'),
    'ellipse_e': (r'椭圆', r'离心率|焦距.*长轴|两焦点.*长轴'),
    'parabola_distance': (r'抛物线', r'准线|焦点', r'距离|多远|相距'),
    'box_diagonal': (r'长方体|长方形箱|方箱', r'对角线|最远|对角|相距'),
    'binomial_exact': (r'独立|互不影响', r'恰|仅|只有|正好|P\s*\(', r'概率|机会|命中率|P\s*\('),
    'hypergeometric': (r'不放回|无放回|等可能|同时抽|一次抽', r'红', r'蓝', r'概率'),
    'complex_norm': (r'复数|复平面|共轭', r'模|距离|平方根|\|[a-z]\|'),
    'vector_dot': (r'向量|数量积|点积|内积|点乘', r'数量积|点积|内积|点乘|·'),
    'motion_distance': (r'匀加速|加速度|每秒.*快|每秒.*增加', r'位移|距离|多远|路程|位置|走了'),
    'motion_speed': (r'匀加速|加速度|每秒.*快|每秒.*增加', r'求.{0,15}速度|问.{0,14}速度|速率|多快|车速是多少|速度为多少|末速度'),
    'friction_speed': (r'摩擦|粗糙', r'速度|速率|多快'),
    'sticky': (r'碰撞|相碰|撞', r'粘|黏|嵌|卡住', r'速度|速率|多快'),
    'gravity_orbit': (r'轨道|环绕|绕行', r'圆形|圆轨道|圆周|轨道.*圆', r'速度|速率|多快'),
    'series_current': (r'串联|串接', r'电流|安培'),
    'parallel_current': (r'并联|并接', r'电流|安培'),
    'magnetic_radius': (r'磁场', r'半径'),
    'induction': (r'磁通|每匝通量', r'电动势|感应电压'),
    'gas_volume': (r'等温|恒温|温度.*不变', r'体积|容积'),
    'wave_speed': (r'波源|波峰|简谐波|波长|振动', r'波速|速率|多快|传播速度'),
    'double_slit': (r'双缝|两条狭缝|一对.{0,20}狭缝', r'条纹|亮纹|暗纹|明纹'),
    'photoelectric': (r'光子|光电效应', r'动能'),
}
UNSUPPORTED = re.compile(
    r'如图|见图|图[中示]|下图|上图|配图|表格|如下表|见表|填入下表|'
    r'微分方程|有限元|拉格朗日乘子|拉普拉斯|傅里叶|线性规划|'
    r'量子|张量|偏微分|迭代法|数值分析|研究生|大学物理|'
    r'反方向|反向|方向相反|减速|电源内阻|含内阻|不计内阻以外|空气阻力|相对论|非匀强|弹性碰撞|斜碰|不粘|不黏|不放回.*独立|'
    r'(?:证明|推导)|分别求|(?:^|\n)\s*\([1-9]\)|<[^>]+>|://'
)


def _scope(text):
    # Match on normalized text while retaining original character offsets for binding.
    normalized = unicodedata.normalize('NFKC', text)
    if (not re.search(r'[\u3400-\u9fff]', text) or UNSUPPORTED.search(normalized)
            or re.search(r'[0-9]\.[0-9]|[0-9][eE][+-]?[0-9]|(?<![0-9])[-−]\s+[0-9]', text)
            or re.search(r'[０-９−–]', text)
            or re.search(r'\d+(?:\.(?![0-9]))?\s*(?:万元|美元|英镑|人民币|千元)', text)
            or sum(normalized.count(mark) for mark in '?？') > 1):
        raise OutOfScope()


# These pairs share input dimensions but their equations answer different questions.
# A finite result cannot resolve a missing topology or an ambiguous target.
CIRCUIT_TOPOLOGY = {
    'series_current': r'串联|串接|无分叉|无旁路|没有旁路|唯一通路|单一通路|依次.{0,32}(?:电阻|接回)|先.{0,24}再.{0,32}负极',
    'parallel_current': r'并联|并接|两条.{0,6}(?:支路|路径|通路)|分别.{0,34}正负|各.{0,8}跨接|各.{0,8}接在.{0,12}正负',
}


def _question(text):
    clauses = re.split(r'[。；;]|[，,](?=\s*(?:求|问|计算|写出))', text.rstrip('。！？?! '))
    for clause in reversed(clauses):
        if re.search(r'求|问|计算|写出|多少|多大|多远|多快', clause):
            return clause
    return clauses[-1]


def _check_assumptions(text, family):
    goal = _question(text)
    if family in CIRCUIT_TOPOLOGY:
        matched = {name for name, pattern in CIRCUIT_TOPOLOGY.items() if re.search(pattern, text)}
        if matched != {family} or not re.search(r'电流|安培', goal):
            raise UncertainModel()
        if family == 'parallel_current' and not re.search(r'总|干路|电源|输出|两[路条].{0,10}(?:电流|安培)', goal):
            raise UncertainModel()
    if family in ('motion_speed', 'motion_distance'):
        asks_distance = re.search(r'位移|路程|距离|多远|相距|行进多长|走了多长|滑过多长|(?:走|行进|滑行|前进)(?:了)?多少(?:米|千米)', goal)
        asks_speed = re.search(r'速度|速率|多快|车速', goal)
        if (asks_distance and family == 'motion_speed') or (asks_speed and not asks_distance and family == 'motion_distance'):
            raise UncertainModel()
        if not re.search(r'匀加速|恒定加速度|同向加速|加速度\s*(?:恒|为|是|\d)|加速度相同|均匀增加|线性递增|每秒[^。；]{0,18}(?:增加|快|加)', text):
            raise UncertainModel()
    if family == 'sticky' and (not re.search(r'静止|停着|停在|未动', text)
                               or not re.search(r'粘|黏|卡住|扣住|扣合|嵌|合体|锁在一起|连成|挂钩|并成', text)
                               or not re.search(r'速度|速率|多快', goal)):
        raise UncertainModel()
    if family == 'binomial_exact' and (not re.search(r'\d+\s*/\s*10(?!\d)', text)
                                      or not re.search(r'独立|互不影响', text)):
        raise UncertainModel()
    if family == 'quadratic_vertex' and re.search(r'零点|求根|解方程|顶点.{0,4}横坐标|对称轴', goal):
        raise UncertainModel()
    if family == 'gas_volume':
        if (not re.search(r'体积|容积|多少升', goal)
                or not re.search(r'等温|恒温|温[^。；]{0,12}(?:不变|恒定)|维持原温度', text)
                or re.search(r'非等温|不等温|(?:不|非)恒温|升温|降温|绝热', text)):
            raise UncertainModel()
    if family == 'friction_speed' and not re.search(r'(?:\bg\s*(?:=|取)|重力加速度(?:取|为)?)\s*10\s*(?:m/s(?:²|\^2)|米/秒(?:²|\^2))', text):
        raise UncertainModel()


def _verify_calculation(code, unit, expected):
    from backend.engine import Engine
    from backend.syntax import parse
    from backend.unit_support import is_quantity

    # The program comes from a fixed template with bounded numeric substitutions.
    result = Engine().evaluate(parse(code))
    if bool(unit) != is_quantity(result):
        raise UncertainModel()
    if unit:
        from pint.errors import PintError
        try:
            result = result.to(unit).magnitude
        except PintError as exc:
            raise UncertainModel() from exc
    if not isfinite(expected) or not isclose(float(result), expected, rel_tol=2e-8, abs_tol=1e-10):
        raise UncertainModel()


def _verify_artifact(folder, filename, expected):
    path = folder / filename
    with path.open('rb') as stream:
        if file_digest(stream, 'sha256').hexdigest() != expected:
            raise ValueError('Model hash mismatch')
    return path


def model_installed(folder=MODEL_DIR):
    return all((folder / name).is_file() for name in ('manifest.json', 'tokenizer.json', 'maggot.onnx', 'ant.onnx'))


@lru_cache(maxsize=2)
def _reader(model, folder):
    try:
        if not model_installed(folder):
            raise FileNotFoundError('Exercise models are not installed')
        import sys
        runtime = folder / 'runtime'
        if runtime.is_dir() and str(runtime) not in sys.path:
            sys.path.insert(0, str(runtime))
        import onnxruntime as ort
        from tokenizers import Tokenizer
        metadata = json.loads((folder / 'manifest.json').read_text(encoding='utf-8'))
        entry = metadata['models'][model]
        if metadata['families'] != FAMILY or metadata['roles'] != ROLES or entry['size'] != MODELS[model]:
            raise ValueError('Incompatible model version')
        tokenizer = Tokenizer.from_file(str(_verify_artifact(folder, 'tokenizer.json', metadata['tokenizer_sha256'])))
        options = ort.SessionOptions()
        options.intra_op_num_threads = 2
        session = ort.InferenceSession(str(_verify_artifact(folder, f'{model}.onnx', entry['sha256'])),
                                       sess_options=options, providers=['CPUExecutionProvider'])
        return tokenizer, session
    except Exception as exc:
        logging.getLogger(__name__).exception("Unable to load exercise model %s", model)
        raise ModelUnavailable() from exc


def model_problem(text, model, folder=MODEL_DIR):
    """Return a template program, typed quantities and their original text spans."""
    text = text.strip()
    _scope(text)
    spans = quantities(text)
    if not spans:
        raise UncertainModel()
    if len(spans) > 14:
        raise OutOfScope()
    tokenizer, session = _reader(model, folder)
    import numpy as np
    parts, previous = [], 0
    for start, end in spans:
        parts.extend((text[previous:start], ' [MASK] '))
        previous = end
    parts.append(text[previous:])
    tokens = tokenizer.encode(''.join(parts)).ids
    candidates = [index for index, token in enumerate(tokens) if token == tokenizer.token_to_id('[MASK]')]
    if len(tokens) > 256 or len(candidates) != len(spans):
        raise OutOfScope()
    points = dict(zip(candidates, spans, strict=True))
    padded = np.zeros((1, 256), dtype=np.int64)
    padded[0, :len(tokens)] = tokens
    candidate_mask = np.zeros((1, 256), dtype=np.bool_)
    candidate_mask[0, candidates] = True
    try:
        logits, pointers = session.run(None, {
            'tokens': padded,
            'mask': padded != 0,
            'candidates': candidate_mask,
        })
    except Exception as exc:
        raise ModelUnavailable() from exc
    if not np.all(np.isfinite(logits)) or not np.all(np.isfinite(pointers)):
        raise UncertainModel()
    family = FAMILY[int(logits[0].argmax())]
    # An explicit ratio and a cumulative goal distinguish geometric sums from
    # arithmetic sums, even when the sequence is given only as a recurrence.
    if family in ('arithmetic_sum', 'geometric_term', 'geometric_sum'):
        goal = _question(text)
        asks_sum = re.search(r'合计|总计|总和|累加|之和|加起来|[Ss]_\s*\d+', goal)
        has_ratio = re.search(r'等比|公比|逐次乘|aₖ₊₁\s*=\s*\d+\s*[*×]?\s*aₖ', text)
        if asks_sum and (family.startswith('geometric_') or has_ratio):
            family = 'geometric_sum'
    if not any(re.search(pattern, text) for pattern in SIGNATURES[family]):
        raise OutOfScope()
    if len(FAMILIES[family].roles) > len(spans):
        raise UncertainModel()
    _check_assumptions(text, family)
    try:
        guesses = constrained_points(text, family, points, pointers[0], require_units=True)
        code, bindings = plan(text, family, points, guesses)
        values = {role: int(text[a:b]) for role, (a, b) in bindings.items()}
        # Check the domain and avoid numeric programs with impractically large results.
        if any(abs(value) > 1000 for value in values.values()):
            raise OutOfScope()
        if family.startswith('geometric_') and values['n'] > 200:
            raise OutOfScope()
        if family == 'quadratic_vertex' and not re.search(r'-\s*\d+\s*[*×]?\s*x(?:²|\^2)', text):
            raise OutOfScope()
        if family == 'ellipse_e' and not values['a'] > values['b'] > 0:
            raise UncertainModel()
        if family == 'circle_chord' and not values['radius'] >= values['distance'] >= 0:
            raise UncertainModel()
        spec = FAMILIES[family]
        expected = spec.reference(*(values[role] for role in spec.roles))
        if family == 'photoelectric' and expected < 0:
            raise UncertainModel()
        _verify_calculation(code, spec.unit, expected)
    except OutOfScope:
        raise
    except (ValueError, TypeError, KeyError, ArithmeticError) as exc:
        raise UncertainModel() from exc
    return family, code, bindings


def notebook(text, model, family, code, bindings):
    spec = FAMILIES[family]
    # A fenced block preserves the problem as text, even if it contains Markdown.
    fence = '`' * max(3, 1 + max((len(m[0]) for m in re.finditer(r'`+', text)), default=0))
    source = f'{fence}\n{text.strip()}\n{fence}'
    quantities_text = ', '.join(f'`{role} = {text.strip()[a:b]}`' for role, (a, b) in bindings.items())
    return {'format': 'calix-notebook', 'version': 1, 'title': f'{spec.subject}习题 · {spec.topic}',
            'cells': [{'id': str(uuid4()), 'mode': 'markdown', 'code': f'## 题目\n\n{source}'},
                      {'id': str(uuid4()), 'mode': 'markdown', 'code': f'## {spec.topic}\n\n{model} · {quantities_text}'},
                      {'id': str(uuid4()), 'mode': 'source', 'code': code}]}
