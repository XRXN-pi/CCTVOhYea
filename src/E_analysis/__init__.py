from . import analysis
from . import test_synthetic
from . import make_fake_inputs
from . import make_figures

def main():
  print("E")
  analysis.main()
  test_synthetic.main()
  make_fake_inputs.main()
  make_figures.main()
