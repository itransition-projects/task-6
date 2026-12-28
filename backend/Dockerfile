FROM mcr.microsoft.com/dotnet/sdk:10.0 AS build
WORKDIR /src

COPY proto/media_service.proto proto/media_service.proto
COPY backend/src/Task6.Domain/Task6.Domain.csproj backend/src/Task6.Domain/
COPY backend/src/Task6.Application/Task6.Application.csproj backend/src/Task6.Application/
COPY backend/src/Task6.Infrastructure/Task6.Infrastructure.csproj backend/src/Task6.Infrastructure/
COPY backend/src/Task6.Api/Task6.Api.csproj backend/src/Task6.Api/
RUN dotnet restore backend/src/Task6.Api/Task6.Api.csproj

COPY backend/src/ backend/src/
RUN dotnet publish backend/src/Task6.Api/Task6.Api.csproj \
    -c Release \
    -o /app/publish \
    --no-restore \
    /p:UseAppHost=false

FROM mcr.microsoft.com/dotnet/aspnet:10.0 AS runtime
WORKDIR /app

COPY --from=build /app/publish .

ENV ASPNETCORE_URLS=http://+:8080
EXPOSE 8080

ENTRYPOINT ["dotnet", "Task6.Api.dll"]
