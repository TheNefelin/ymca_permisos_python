def is_valid_rut(rut: str) -> bool:
  """Valida formato y dígito verificador (módulo 11) de un RUT chileno."""
  clean = rut.strip().replace(".", "").upper()
  if "-" not in clean:
    return False

  number, dv = clean.rsplit("-", 1)
  if not number.isdigit() or not 1 <= len(number) <= 8:
    return False
  if dv not in "0123456789K":
    return False

  total = 0
  factor = 2
  for digit in reversed(number):
    total += int(digit) * factor
    factor = 2 if factor == 7 else factor + 1

  remainder = 11 - (total % 11)
  expected = "0" if remainder == 11 else "K" if remainder == 10 else str(remainder)
  return dv == expected
