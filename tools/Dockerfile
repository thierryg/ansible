# Converter with all its dependencies. "make pdf-docker" builds the PDF files with it.
FROM node:24-trixie-slim
ENV PUPPETEER_SKIP_DOWNLOAD=1 PUPPETEER_EXECUTABLE_PATH=/usr/bin/chromium MD2PDF_NO_SANDBOX=1 \
    SOURCE_DATE_EPOCH=1798502400 LANG=C.UTF-8 PATH=/opt/venv/bin:$PATH
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      chromium fonts-dejavu libpango-1.0-0 libpangoft2-1.0-0 python3 python3-venv \
 && rm -rf /var/lib/apt/lists/*
WORKDIR /src
COPY requirements.txt ./
RUN python3 -m venv /opt/venv && pip install --no-cache-dir -r requirements.txt
COPY tools/package.json tools/package-lock.json tools/
RUN cd tools && npm ci --no-audit --no-fund
COPY . .
# Everything goes to stderr except the archive of the PDF files.
CMD ["sh", "-c", "for o in '--format slides' '--format handbook' '--format slides --track talk'; do python3 tools/md2pdf.py $o >&2 || exit 1; done; tar -C build -c slides.pdf handbook.pdf slides-talk.pdf"]
