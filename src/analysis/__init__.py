from . import analysis
from . import test_synthetic
from . import make_figures

def main():
  print("======== analysis ========")
  analysis.main()
  test_synthetic.main()
  make_figures.main()
