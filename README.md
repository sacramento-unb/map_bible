# Atlas bíblico

Aplicação para explorar narrativas do Novo Testamento, texto bíblico integral das passagens selecionadas e seus lugares em mapas de seis recortes cronológicos.

## Executar

Requer Docker Compose.

```bash
docker compose up --build
```

Abra `http://localhost:3000`. A API documentada fica em `http://localhost:8000/docs` e o estado em `/api/health`.

## Arquitetura

- Frontend em Next.js (a solicitação dizia “Nest.js”; foi interpretado como Next.js por se tratar de frontend).
- API em FastAPI.
- PostgreSQL com PostGIS para os pontos geográficos e associações entre passagens e lugares.
- Mapa Leaflet com base raster de tiles OpenStreetMap e camadas de polígonos e pontos vetoriais.

O primeiro arranque carrega os dados bíblicos e geográficos no PostgreSQL. A senha do banco no Compose é apenas de desenvolvimento.

## Recortes geográficos

A visualização oferece o reino de Herodes, a divisão entre seus sucessores após 4 a.C., o contexto do ministério de Jesus, Judeia romana no período da paixão, a expansão da igreja em Atos e uma camada de comparação atual. Os polígonos históricos e contemporâneos deste protótipo são esquemáticos, servem para orientação regional e não representam levantamento cartográfico de fronteiras. Os lugares mencionados em cada passagem aparecem coloridos no texto e com a mesma cor no mapa, com rótulos vetoriais permanentes em português. Também são sobrepostos nomes regionais em português. A base raster física vem do World Physical Map da Esri. Ruas, limites e rótulos vêm de tiles vetoriais da Stadia, com prioridade ao campo `name:pt` e fallback para transliteração latina. Os vetores históricos próprios e os lugares bíblicos são sobrepostos em português via MapLibre e PostGIS. Em `localhost`, a Stadia permite desenvolvimento sem chave e sujeita a limites estritos, conforme a [documentação de autenticação](https://docs.stadiamaps.com/authentication/). A base raster física não traz nomes de lugares, evitando rótulos em outros idiomas.

## Texto e referências

As passagens são apresentadas integralmente na tradução Almeida 1911, em domínio público. Fonte de dados JSON: [smart-bible-versions, Almeida 1911](https://github.com/barretogustavo/smart-bible-versions). O arquivo distribuído é `data/almeida-1911.json`.

Fontes de contexto histórico e cartográfico consultadas:

- [BYU Studies, Judea and surrounding regions](https://byustudies.byu.edu/online-book/charting-the-new-testament/665)
- [BYU Religious Studies Center, Judea as a Roman Province](https://rsc.byu.edu/sites/default/files/pub_content/pdf/9%20Judea%20as%20a%20Roman%20Province%2C%20AD%206-66.pdf)
- [University of South Florida, Palestine in New Testament times](https://etc.usf.edu/maps/pages/10400/10496/10496.pdf)
- [Church of Jesus Christ, New Testament geography](https://www.churchofjesuschrist.org/study/manual/scripture-helps-new-testament/00-intro/004-new-testament-geography?lang=eng)
- [Esri World Physical Map](https://services.arcgisonline.com/ArcGIS/rest/services/World_Physical_Map/MapServer)
- [Stadia Maps, tiles vetoriais e personalização de rótulos](https://docs.stadiamaps.com/tutorials/changing-the-map-label-language/)

## Limites do protótipo

A cronologia do nascimento de Jesus é aproximada. A divisão administrativa romana e os limites de regiões históricas variaram e são discutidos. Os mapas atuais usam contornos esquemáticos, com áreas contestadas claramente descritas, e não devem ser usados para navegação ou como fonte de fronteiras oficiais. A disponibilidade dos tiles depende de conexão externa e das regras de uso do OpenStreetMap.

A Esri anunciou a retirada do serviço World Shaded Relief em março de 2028. O serviço World Physical Map usado como fundo sem rótulos está na mesma lista de basemaps legados. Se a Esri encerrar esse endpoint, será necessário trocar a fonte raster; os rótulos vetoriais em português continuarão independentes dela. Consulte o [cronograma oficial de retirada](https://www.esri.com/arcgis-blog/products/arcgis-living-atlas/announcements/sunsetting-legacy-basemaps).
