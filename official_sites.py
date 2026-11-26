"""Curated HTTPS homepages and exact, known hostnames. No wildcard trust."""

SITES = [
    ("Abu Dhabi Police", "https://www.adpolice.gov.ae/", "adpolice.gov.ae", "adpolice.ae"),
    ("Dubai Police", "https://www.dubaipolice.gov.ae/", "dubaipolice.gov.ae"),
    ("UAE Government Portal", "https://u.ae/", "u.ae"),
    ("TAMM", "https://www.tamm.abudhabi/", "tamm.abudhabi"),
    ("UAE Ministry of Interior", "https://moi.gov.ae/", "moi.gov.ae"),
    ("UAE ICP", "https://icp.gov.ae/", "icp.gov.ae"),
    ("UAE PASS", "https://uaepass.ae/", "uaepass.ae"),
    ("Central Bank of the UAE", "https://www.centralbank.ae/", "centralbank.ae"),
    ("Emirates Post", "https://www.emiratespost.ae/", "emiratespost.ae"),
    ("Emirates NBD", "https://www.emiratesnbd.com/", "emiratesnbd.com"),
    ("First Abu Dhabi Bank", "https://www.bankfab.com/", "bankfab.com"),
    ("e& UAE", "https://www.eand.ae/en/index.html", "eand.ae", "etisalat.ae"),
    ("du", "https://www.du.ae/", "du.ae"),
    ("Emirates", "https://www.emirates.com/", "emirates.com"),
    ("Etihad Airways", "https://www.etihad.com/", "etihad.com"),
    ("Google", "https://www.google.com/", "google.com", "google.ae"),
    ("Apple", "https://www.apple.com/", "apple.com"),
    ("Microsoft", "https://www.microsoft.com/", "microsoft.com"),
    ("Amazon", "https://www.amazon.ae/", "amazon.ae", "amazon.com"),
    ("PayPal", "https://www.paypal.com/", "paypal.com"),
    ("GitHub", "https://github.com/", "github.com"),
    ("DHL", "https://www.dhl.com/", "dhl.com"),
    ("FedEx", "https://www.fedex.com/", "fedex.com"),
]

DIRECTORY = {
    hostname: (name, url)
    for name, url, *domains in SITES
    for domain in domains
    for hostname in (domain, "www." + domain)
}
DIRECTORY.update({
    "accounts.google.com": ("Google Accounts", "https://accounts.google.com/"),
    "support.apple.com": ("Apple Support", "https://support.apple.com/"),
})


def resembles_official(host):
    if host in DIRECTORY:
        return False
    labels = host.split(".")
    return any(
        labels[index:index + len(parts)] == parts
        for _, _, *domains in SITES
        for domain in domains
        for parts in (domain.split("."),)
        for index in range(len(labels) - len(parts))
    )
