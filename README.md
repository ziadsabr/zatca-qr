# zatca-qr

Generate and validate ZATCA (Saudi e-invoice) QR codes. Zero dependencies.
مكتبة بايثون صغيرة لتوليد رموز QR للفاتورة الإلكترونية السعودية وفكها والتحقق منها.

## Features
- Encode Phase 1 tags 1-5 (seller, VAT number, timestamp, total, VAT) as TLV + Base64
- Decode and validate a QR payload
- Arabic seller names (UTF-8) supported
- Phase 2 tags (6-9) are preserved when decoding

## Usage
Copy `zatca_qr.py` into your project.

    from zatca_qr import encode, decode

    payload = encode(
        seller_name="شركة الأفق للتجارة",
        vat_number="300000000000003",
        timestamp="2026-12-20T10:00:00Z",
        total="115.00",
        vat_total="15.00",
    )
    print(decode(payload))

## Tests
    python -m unittest

## Roadmap
- Phase 2 signing tags (6-9)
- PyPI package
- JavaScript port

## License
MIT