from src.core.rut import is_valid_rut


def test_rut_valido():
  assert is_valid_rut("12345678-5")
  assert is_valid_rut("11111111-1")
  assert is_valid_rut("22222222-2")


def test_rut_con_puntos_y_minuscula():
  assert is_valid_rut("12.345.678-5")
  assert is_valid_rut("11.111.111-k") is False  # el DV real es 1, no K


def test_rut_con_digito_verificador_incorrecto():
  assert not is_valid_rut("12345678-9")
  assert not is_valid_rut("11111111-2")


def test_rut_mal_formado():
  assert not is_valid_rut("")
  assert not is_valid_rut("12345678")
  assert not is_valid_rut("123456789")
  assert not is_valid_rut("123456789-1")
  assert not is_valid_rut("abcdefgh-1")
