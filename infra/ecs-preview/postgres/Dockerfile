FROM postgres:17-alpine@sha256:84962f84a57fd2e6333de040999ad81cb6497e10bbf428579955fec06c5db325
RUN test "$(id -u postgres):$(id -g postgres)" = "70:70" && command -v flock && ! command -v perl
