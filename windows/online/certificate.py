"""Create a per-install host identity with the bundled cryptography library."""
from datetime import datetime, timedelta, timezone
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization as io
from cryptography.hazmat.primitives.asymmetric import ec

def create(cert,key,local_test=False):
    private=ec.generate_private_key(ec.SECP256R1())
    name=x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME,'Last Moon player host')])
    now=datetime.now(timezone.utc)
    builder=(x509.CertificateBuilder().subject_name(name).issuer_name(name)
        .public_key(private.public_key()).serial_number(x509.random_serial_number())
        .not_valid_before(now-timedelta(minutes=2)).not_valid_after(now+timedelta(days=3650))
        )
    if local_test:
        import ipaddress
        names=x509.SubjectAlternativeName([x509.IPAddress(ipaddress.ip_address("127.0.0.1"))])
        builder=builder.add_extension(names,critical=False)
    public=builder.sign(private,hashes.SHA256())
    key.write_bytes(private.private_bytes(io.Encoding.PEM,io.PrivateFormat.PKCS8,io.NoEncryption()))
    cert.write_bytes(public.public_bytes(io.Encoding.PEM))
