from backend.document_formulas import format_document_source


def test_formula_export_keeps_original_expression():
    formulas = format_document_source('a = 1/3;\nIntegrate[Sqrt[1+x^2]/2,{x,0,Pi}]\nSum[k^2,{k,1,4}]')
    assert formulas == [
        {'latex': r'a = \frac{1}{3}', 'can_bind': False},
        {'latex': r'\int_{0}^{\pi} \frac{\sqrt{1 + x^{2}}}{2}\,\mathrm{d}x', 'can_bind': True},
        {'latex': r'\sum_{k=1}^{4} k^{2}', 'can_bind': True},
    ]


def test_unsupported_or_malformed_input_is_left_as_source():
    assert format_document_source('x = 1; Plot[x^2,{x,0,1}]') is None
    assert format_document_source('Sqrt[') is None
    assert not format_document_source('(x == 2)')[0]['can_bind']


def test_matrix_derivative_and_units():
    formulas = format_document_source('D[f[x],{x,2}]\n{{1,2},{3,4}}\n890[m/s]')
    assert formulas[0]['latex'].startswith(r'\frac{\partial^{2}}{\partial x^{2}}')
    assert formulas[1]['latex'] == r'\begin{pmatrix}1 & 2\\3 & 4\end{pmatrix}'
    assert formulas[2]['latex'] == r'890\,\left[\mathrm{m/{s}}\right]'
