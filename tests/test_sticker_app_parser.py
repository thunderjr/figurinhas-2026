from figurinha_eye.sticker_app_parser import parse_sticker_list


def test_parses_repeated_tracker_export():
    text = (
        "MEX: 14(2x)RSA: 2(1x)KOR: 14(1x)"
        "CAN: 10(1x), 11(1x)"
        "BRA: 11(2x), 13(1x), 15(2x)"
        "GHA: 13(3x)"
    )

    result = parse_sticker_list(text)

    assert result["CAN"] == {"10": 1, "11": 1}
    assert result["BRA"] == {"11": 2, "13": 1, "15": 2}
    assert result["GHA"] == {"13": 3}


def test_parses_missing_tracker_export_with_concatenated_lines():
    text = """
Figurinhas App - Lista

Faltantes
FWC 🌎: 1, 2, 3, 4
MEX 🇲🇽: 1, 2, 14
COD 🇨🇩: 18, 19, 20UZB 🇺🇿: 1, 2, 3PAN 🇵🇦: 18, 19, 20Baixe o apphttps://www.figuritas.app/pt/baixar
"""

    result = parse_sticker_list(text)

    assert result["FWC"]["1"] == 1
    assert result["MEX"]["14"] == 1
    assert result["COD"]["20"] == 1
    assert result["UZB"]["1"] == 1
    assert result["PAN"]["20"] == 1
