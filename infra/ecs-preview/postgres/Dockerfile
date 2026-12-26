FROM postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325
RUN apk add --upgrade --no-cache flock 'krb5-libs>=1.22.5-r0' 'busybox>=1.38.0-r13' \
    && test "$(id -u postgres):$(id -g postgres)" = "70:70" \
    && flock --version \
    && ! command -v perl
