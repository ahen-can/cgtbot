from urllib.parse import urljoin

BASE_URL = "https://www.cgtmse.in"


DOCUMENT_EXTENSIONS = (

    ".pdf",

    ".doc",

    ".docx",

    ".xls",

    ".xlsx",

    ".ppt",

    ".pptx",

    ".zip",

    ".rar",

)


IMAGE_EXTENSIONS = (

    ".jpg",

    ".jpeg",

    ".png",

    ".gif",

    ".bmp",

    ".svg",

    ".webp",

)


def normalize_url(url):

    url = urljoin(BASE_URL, url)

    url = url.replace("%20", " ")

    return url


def is_image(url):

    url = url.lower()

    return any(ext in url for ext in IMAGE_EXTENSIONS)


def is_document(url):

    if is_image(url):

        return False

    lower = url.lower()

    if "default/viewfile" in lower:

        return True

    return any(ext in lower for ext in DOCUMENT_EXTENSIONS)


def get_document_type(url):

    lower = url.lower()

    if ".pdf" in lower:

        return "pdf"

    if ".docx" in lower:

        return "docx"

    if ".doc" in lower:

        return "doc"

    if ".xlsx" in lower:

        return "xlsx"

    if ".xls" in lower:

        return "xls"

    if ".pptx" in lower:

        return "pptx"

    if ".ppt" in lower:

        return "ppt"

    if ".zip" in lower:

        return "zip"

    if ".rar" in lower:

        return "rar"

    return "document"


def is_hindi(url, title):

    text = (url + " " + title).lower()

    keywords = (

        "hindi",

        "हिंदी",

        "_hindi",

        "-hindi",

        " hindi",

        "hindicircular",

    )

    return any(k in text for k in keywords)