"""Sparse solver shared by LinearSolve and the finite-element module."""
import numpy as np
from scipy.sparse.linalg import spsolve
from backend.components import ROOT

from backend.native import kernel


def solve(matrix, load):
    rhs = np.asarray(load, dtype=np.float64)
    n, columns = matrix.shape
    if n != columns or rhs.shape != (n,):
        raise ValueError('Sparse LinearSolve requires a square matrix and matching vector')
    if kernel.available and (ROOT / 'pde/native/mkl_rt.2.dll').is_file():
        return kernel.sparse_solve(matrix, rhs)
    result = spsolve(matrix.tocsc(), rhs, use_umfpack=False)
    if not np.isfinite(result).all():
        raise ValueError('Sparse solve failed; check constraints and conditioning')
    kernel.record_execution('sparse_solve', 'SuperLU', 1)
    return result
