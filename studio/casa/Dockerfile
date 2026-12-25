# Integração comunitária da Sonoff (MIT), em versão fixa e conferida por SHA-256.
FROM alpine:3.22
ADD --checksum=sha256:9ba430f7871a330698d04207dcbb738f3da410dda4c84e17480e516e0e537485 \
    https://github.com/AlexxIT/SonoffLAN/archive/refs/tags/v3.13.3.tar.gz /sonoff.tgz
CMD ["sh", "-c", "mkdir -p /config/custom_components && tar xzf /sonoff.tgz -C /tmp && rm -rf /config/custom_components/sonoff && cp -r /tmp/SonoffLAN-3.13.3/custom_components/sonoff /config/custom_components/"]
