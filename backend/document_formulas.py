"""Typeset the parsed notebook input without evaluating it."""
import re

from backend.syntax import InputError, parse


class UnsupportedFormula(ValueError):
    pass


_GREEK = dict(zip(
    'αβγδεζηθικλμνξοπρστυφχψωΓΔΘΛΞΠΣΦΨΩ',
    r'\alpha \beta \gamma \delta \epsilon \zeta \eta \theta \iota \kappa \lambda \mu \nu \xi o \pi \rho \sigma \tau \upsilon \phi \chi \psi \omega \Gamma \Delta \Theta \Lambda \Xi \Pi \Sigma \Phi \Psi \Omega'.split(),
))
_OPERATORS = {'*': r'\cdot ', '==': '=', '!=': r'\ne ', '<=': r'\le ', '>=': r'\ge ',
              '->': r'\to ', '&&': r'\land ', '||': r'\lor '}
_FUNCTIONS = {'Sin': r'\sin', 'Cos': r'\cos', 'Tan': r'\tan', 'Cot': r'\cot',
              'ArcSin': r'\arcsin', 'ArcCos': r'\arccos', 'ArcTan': r'\arctan',
              'Log': r'\ln', 'Min': r'\min', 'Max': r'\max', 'Det': r'\det',
              'Gamma': r'\Gamma', 'Erf': r'\operatorname{erf}'}
_PRECEDENCE = {'=': 3, '->': 5, '||': 7, '&&': 8, '==': 10, '!=': 10, '<': 10,
               '>': 10, '<=': 10, '>=': 10, '+': 20, '-': 20, '*': 30, '/': 30, '^': 40}


def escape(value):
    reserved = {'\\': r'\textbackslash{}', '^': r'\textasciicircum{}', '~': r'\textasciitilde{}'}
    return ''.join(reserved.get(c, '\\' + c if c in '#$%&_{}' else c) for c in value)


def symbol(name):
    constants = {'Pi': r'\pi', 'E': r'\mathrm{e}', 'I': r'\mathrm{i}', 'Infinity': r'\infty'}
    if name in constants:
        return constants[name]
    if match := re.fullmatch(r'([^\W\d_])_(\d+)', name):
        return symbol(match[1]) + '_{' + match[2] + '}'
    if name in _GREEK:
        return _GREEK[name]
    return name if re.fullmatch('[A-Za-z]', name) else r'\mathrm{' + escape(name) + '}'


def ungroup(node):
    return node.args[0] if node.kind == 'group' else node


def call(head, args):
    name = head.value if head.kind == 'symbol' else ''
    if name in {'Integrate', 'Sum', 'Product'} and len(args) >= 2:
        integrand, *domains = args
        operator = {'Integrate': r'\int', 'Sum': r'\sum', 'Product': r'\prod'}[name]
        value = render(integrand)
        for domain in domains:
            if name == 'Integrate' and domain.kind == 'symbol':
                value = operator + ' ' + value + r'\,\mathrm{d}' + render(domain)
            elif domain.kind == 'list' and len(domain.args) == 3:
                variable, low, high = map(render, domain.args)
                if name == 'Integrate':
                    value = operator + '_{' + low + '}^{' + high + '} ' + value + r'\,\mathrm{d}' + variable
                else:
                    value = operator + '_{' + variable + '=' + low + '}^{' + high + '} ' + value
            else:
                raise UnsupportedFormula
        return value
    if name == 'D' and len(args) == 2:
        expr, variable = args
        order = ''
        if variable.kind == 'list' and len(variable.args) == 2:
            variable, degree = variable.args
            order = '^{' + render(degree) + '}'
        if variable.kind == 'symbol':
            return (r'\frac{\partial' + order + r'}{\partial ' + render(variable) + order + '}'
                    + r'\left(' + render(expr) + r'\right)')
        raise UnsupportedFormula
    if name == 'Limit' and len(args) == 2 and args[1].kind == 'binary' and args[1].value == '->':
        return r'\lim_{' + render(args[1]) + '} ' + render(args[0], 31)
    values = list(map(render, args))
    if len(values) == 1:
        value, = values
        if name == 'Sqrt':
            return r'\sqrt{' + value + '}'
        if name == 'Exp':
            return r'\mathrm{e}^{' + value + '}'
        if name == 'Abs':
            return r'\left|' + value + r'\right|'
        if name in {'Floor', 'Ceiling'}:
            delimiter = 'floor' if name == 'Floor' else 'ceil'
            return r'\left\l' + delimiter + ' ' + value + r'\right\r' + delimiter
    if name == 'Subscript' and len(values) == 2:
        return values[0] + '_{' + values[1] + '}'
    if name == 'Log' and len(values) == 2:
        return r'\log_{' + values[0] + r'}\left(' + values[1] + r'\right)'
    if name == 'Binomial' and len(values) == 2:
        return r'\binom{' + '}{'.join(values) + '}'
    if name in _FUNCTIONS:
        function = _FUNCTIONS[name]
    elif head.kind == 'number' and len(values) == 1:
        return render(head) + r'\,\left[\mathrm{' + unit(args[0]) + r'}\right]'
    elif re.fullmatch(r'[^\W\d_](?:_\d+)?', name) or head.kind == 'postfix' and head.value == "'":
        function = render(head)
    else:
        raise UnsupportedFormula
    return function + r'\left(' + ', '.join(values) + r'\right)'


def unit(node):
    if node.kind in {'number', 'symbol'}:
        return escape(node.value)
    if node.kind == 'group':
        return '(' + unit(node.args[0]) + ')'
    if node.kind == 'unary':
        return node.value + unit(node.args[0])
    if node.kind == 'binary' and node.value in '*/^':
        left, right = map(unit, node.args)
        return left + {'*': r'\cdot ', '/': '/', '^': '^'}[node.value] + '{' + right + '}'
    raise UnsupportedFormula


def render(node, minimum=0):
    if node.kind == 'group':
        return r'\left(' + render(node.args[0]) + r'\right)'
    if node.kind == 'number':
        parts = re.split('[eE]', node.value)
        return parts[0] if len(parts) == 1 else parts[0] + r'\times 10^{' + str(int(parts[1])) + '}'
    if node.kind == 'symbol':
        return symbol(node.value)
    if node.kind == 'list':
        if (node.args and all(row.kind == 'list' and row.args for row in node.args)
                and len({len(row.args) for row in node.args}) == 1):
            rows = (' & '.join(map(render, row.args)) for row in node.args)
            return r'\begin{pmatrix}' + r'\\'.join(rows) + r'\end{pmatrix}'
        return r'\left\{' + ', '.join(map(render, node.args)) + r'\right\}'
    if node.kind == 'call':
        return call(node.args[0], node.args[1:])
    if node.kind == 'postfix':
        return render(node.args[0], 60) + (r'^{\circ}' if node.value == '°' else node.value)
    if node.kind == 'unary':
        value = node.value + render(node.args[0], 35)
        return r'\left(' + value + r'\right)' if minimum > 35 else value
    if node.kind != 'binary':
        raise UnsupportedFormula
    left, right = node.args
    op = node.value
    precedence = _PRECEDENCE[op]
    if op == '/':
        return r'\frac{' + render(ungroup(left)) + '}{' + render(ungroup(right)) + '}'
    if op == '^':
        return render(left, 41) + '^{' + render(ungroup(right)) + '}'
    value = render(left, precedence) + ' ' + _OPERATORS.get(op, op) + ' ' + render(right, precedence + 1)
    return r'\left(' + value + r'\right)' if minimum > precedence else value


def format_document_source(source):
    """Keep statement boundaries and fall back to literal source per unsupported cell."""
    try:
        root = parse(source)
    except (InputError, RecursionError):
        return None
    statements = []
    for line in root.args if root.kind == 'program' else (root,):
        for node in line.args if line.kind == 'sequence' else (line,):
            if node.kind == 'null':
                continue
            try:
                value = ungroup(node)
                statements.append({'latex': render(node), 'can_bind': value.kind != 'string' and
                                   not (value.kind == 'binary' and _PRECEDENCE[value.value] <= 10)})
            except (UnsupportedFormula, RecursionError, ValueError):
                return None
    return statements or None
