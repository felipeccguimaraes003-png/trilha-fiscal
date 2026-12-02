# Calculadora de Tributos oficial da Receita Federal (regime geral), licença MIT.
# Fonte: https://github.com/ReceitaFederal/calculadora-rtc-regime-regular
# A versão fica fixa (tag + commit) para que toda simulação seja reproduzível.
ARG VERSAO=1.7.3
ARG COMMIT=354241487cc78173aa4836084b4a29c4da29d353

# O mvnw do repositório depende de um .jar que não vem no git; usamos a imagem oficial do Maven.
FROM maven:3.9-eclipse-temurin-25 AS build
ARG VERSAO
ARG COMMIT
RUN apt-get update && apt-get install -y --no-install-recommends git && rm -rf /var/lib/apt/lists/*
WORKDIR /src
RUN git clone --depth 1 --branch ${VERSAO} https://github.com/ReceitaFederal/calculadora-rtc-regime-regular.git . \
 && test "$(git rev-parse HEAD)" = "${COMMIT}" \
 || (echo "Commit diferente do esperado: a tag ${VERSAO} mudou" && exit 1)
RUN mkdir -p calculadora/db \
 && mvn -q flyway:migrate -Dflyway.configFiles=./flyway/flyway-pro.conf --batch-mode --errors \
 && mvn -q clean package -DskipTests --batch-mode \
 && sha256sum calculadora/db/calculadora-pro.db > calculadora/db/calculadora-pro.db.sha256

FROM eclipse-temurin:25-jre
ARG VERSAO
ARG COMMIT
LABEL org.opencontainers.image.source="https://github.com/ReceitaFederal/calculadora-rtc-regime-regular" \
      org.opencontainers.image.version="${VERSAO}" \
      org.opencontainers.image.revision="${COMMIT}"
RUN apt-get update && apt-get install -y --no-install-recommends curl && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY --from=build /src/target/api-regime-geral.jar ./api-regime-geral.jar
COPY --from=build /src/calculadora/db ./calculadora/db
ENV CALCULADORA_VERSAO=${VERSAO} CALCULADORA_COMMIT=${COMMIT} VERSAO_OFFLINE_URL=http://127.0.0.1:1/desligado
EXPOSE 8080
HEALTHCHECK --interval=10s --timeout=5s --start-period=60s --retries=12 \
  CMD curl -fs http://localhost:8080/api/calculadora/dados-abertos/versao || exit 1
CMD ["java", "-Dspring.profiles.active=offline", "-jar", "api-regime-geral.jar"]
