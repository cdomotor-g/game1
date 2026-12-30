"""Every medal's design by its id: sheet.A[id](px_per_mm, metal) -> relief.Relief"""
from designs import ALL; import designs2, designs3
A = {**ALL, **designs2.MORE1, **designs3.MORE2}
