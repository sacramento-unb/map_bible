import json, os, re
from pathlib import Path
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import create_engine, text

DATABASE_URL = os.getenv('DATABASE_URL', 'postgresql+psycopg://mapbible:mapbible@localhost:5432/mapbible')
engine = create_engine(DATABASE_URL, pool_pre_ping=True)
DATA = Path(__file__).resolve().parents[1] / 'data' / 'almeida-1911.json'

PERIODS = [
 {'id':'nascimento','label':'Nascimento de Jesus · c. 6–4 a.C.','date':'c. 6–4 a.C.','summary':'Reino cliente de Herodes, o Grande, sob hegemonia romana. A data do nascimento é aproximada e debatida.','geojson':{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'Reino de Herodes, o Grande','kind':'realm'},'geometry':{'type':'Polygon','coordinates':[[[34.15,29.45],[34.85,29.45],[35.55,30.65],[35.65,31.25],[35.55,32.25],[35.15,33.05],[34.35,33.05],[34.15,32.15],[34.15,29.45]]]}}]}},
 {'id':'tetrarquia','label':'Divisão herodiana · 4 a.C.–6 d.C.','date':'4 a.C.–6 d.C.','summary':'Após a morte de Herodes, o território foi repartido: Arquelau recebeu Judeia, Samaria e Idumeia; Antipas, Galileia e Pereia; Filipe, territórios a nordeste.','geojson':{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'Arquelau · Judeia, Samaria e Idumeia','kind':'archelaus'},'geometry':{'type':'Polygon','coordinates':[[[34.15,29.45],[35.15,29.45],[35.6,30.6],[35.65,31.25],[35.55,32.25],[35.1,32.5],[34.45,32.35],[34.2,31.55],[34.15,29.45]]]}},{'type':'Feature','properties':{'name':'Antipas · Galileia e Pereia','kind':'antipas'},'geometry':{'type':'Polygon','coordinates':[[[34.8,31.85],[35.55,31.7],[35.85,32.25],[35.75,33.05],[35.1,33.1],[34.75,32.7],[34.8,31.85]]]}},{'type':'Feature','properties':{'name':'Filipe · nordeste','kind':'philip'},'geometry':{'type':'Polygon','coordinates':[[[35.45,32.45],[36.3,32.45],[36.45,33.45],[35.75,33.55],[35.45,33.05],[35.45,32.45]]]}}]}},
 {'id':'ministerio','label':'Ministério de Jesus · c. 26–30 d.C.','date':'c. 26–30 d.C.','summary':'Jesus atua sobretudo na Galileia, sob Herodes Antipas. Judeia e Samaria estavam sob administração romana de Pôncio Pilatos; Filipe governava a nordeste.','geojson':{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'Galileia · Antipas','kind':'antipas'},'geometry':{'type':'Polygon','coordinates':[[[34.85,32.45],[35.5,32.25],[35.8,32.75],[35.55,33.1],[34.95,33.12],[34.7,32.75],[34.85,32.45]]]}},{'type':'Feature','properties':{'name':'Pereia · Antipas','kind':'antipas'},'geometry':{'type':'Polygon','coordinates':[[[35.45,31.65],[36.1,31.55],[36.15,32.45],[35.7,32.6],[35.45,32.15],[35.45,31.65]]]}},{'type':'Feature','properties':{'name':'Judeia e Samaria · administração romana','kind':'roman'},'geometry':{'type':'Polygon','coordinates':[[[34.85,31.25],[35.55,31.2],[35.65,32.4],[34.9,32.55],[34.7,31.9],[34.85,31.25]]]}}]}},
 {'id':'paixao','label':'Paixão e ressurreição · c. 30 d.C.','date':'c. 30 d.C.','summary':'Jerusalém fica na Judeia romana. A narrativa final dos Evangelhos concentra-se em Jerusalém e arredores. As fronteiras são aproximadas.','geojson':{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'Província romana da Judeia · área aproximada','kind':'roman'},'geometry':{'type':'Polygon','coordinates':[[[34.55,30.0],[35.2,29.85],[35.6,30.7],[35.65,31.3],[35.5,32.15],[34.9,32.35],[34.6,31.6],[34.55,30.0]]]}}]}},
 {'id':'igreja','label':'Igreja primitiva · c. 30–60 d.C.','date':'c. 30–60 d.C.','summary':'A narrativa de Atos acompanha a expansão de Jerusalém para Judeia, Samaria, Síria e o Mediterrâneo oriental, dentro de províncias romanas em transformação.','geojson':{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'Província romana da Judeia · referência regional','kind':'roman'},'geometry':{'type':'Polygon','coordinates':[[[34.5,29.9],[35.25,29.8],[35.65,30.7],[35.65,31.35],[35.4,32.3],[34.75,32.4],[34.55,31.6],[34.5,29.9]]]}}]}},
 {'id':'atual','label':'Mapa atual · fronteiras contemporâneas','date':'Atual','summary':'Mapa de comparação contemporâneo. As fronteiras e o estatuto político de algumas áreas são disputados e podem diferir entre fontes.','geojson':{'type':'FeatureCollection','features':[{'type':'Feature','properties':{'name':'Israel · contorno esquemático','kind':'current'},'geometry':{'type':'Polygon','coordinates':[[[34.27,29.5],[34.95,29.5],[35.55,30.5],[35.55,31.15],[35.6,32.0],[35.2,33.1],[34.9,33.1],[34.7,32.5],[34.55,31.7],[34.4,31.4],[34.27,29.5]]]}},{'type':'Feature','properties':{'name':'Cisjordânia · contorno esquemático','kind':'westbank'},'geometry':{'type':'Polygon','coordinates':[[[35.05,31.35],[35.55,31.35],[35.55,32.45],[35.0,32.45],[35.05,31.35]]]}},{'type':'Feature','properties':{'name':'Faixa de Gaza · contorno esquemático','kind':'gaza'},'geometry':{'type':'Polygon','coordinates':[[[34.22,31.22],[34.35,31.22],[34.35,31.6],[34.22,31.6],[34.22,31.22]]]}}]}}
]

# Passages use the public-domain Almeida 1911 text. Ranges are inclusive.
PASSAGES = [
('nascimento','Nascimento de Jesus',[('Lucas 2:1–20','Lc',2,1,2,20),('Mateus 1:18–25','Mt',1,18,1,25)],['Belém','Nazaré','Jerusalém']),
('nascimento','Visita dos magos e fuga para o Egito',[('Mateus 2:1–23','Mt',2,1,2,23)],['Belém','Jerusalém','Egito','Nazaré']),
('nascimento','Jesus no templo aos doze anos',[('Lucas 2:41–52','Lc',2,41,2,52)],['Jerusalém','Nazaré']),
('tetrarquia','Pregação de João Batista',[('Mateus 3:1–12','Mt',3,1,3,12),('Lucas 3:1–20','Lc',3,1,3,20)],['Judeia','Jordão']),
('ministerio','Batismo de Jesus',[('Mateus 3:13–17','Mt',3,13,3,17),('Marcos 1:9–11','Mc',1,9,1,11)],['Jordão']),
('ministerio','Tentação de Jesus no deserto',[('Mateus 4:1–11','Mt',4,1,4,11),('Lucas 4:1–13','Lc',4,1,4,13)],['Judeia']),
('ministerio','Chamado dos primeiros discípulos',[('Mateus 4:18–22','Mt',4,18,4,22),('João 1:35–51','Jo',1,35,1,51)],['Jordão','Galileia','Nazaré']),
('ministerio','Milagres e ensinamentos na Galileia',[('Mateus 4:23–25','Mt',4,23,4,25),('Marcos 1:1–5:43','Mc',1,1,5,43)],['Galileia','Cafarnaum']),
('ministerio','Sermão do Monte',[('Mateus 5:1–7:29','Mt',5,1,7,29)],['Galileia']),
('ministerio','Parábolas do reino de Deus',[('Mateus 13:1–58','Mt',13,1,13,58),('Marcos 4:1–34','Mc',4,1,4,34),('Lucas 15:1–32','Lc',15,1,15,32)],['Galileia']),
('ministerio','Multiplicação dos pães e caminhada sobre o mar',[('Mateus 14:13–33','Mt',14,13,14,33),('João 6:1–21','Jo',6,1,6,21)],['Galileia','Mar da Galileia']),
('ministerio','Confissão de Pedro e transfiguração',[('Mateus 16:13–17:13','Mt',16,13,17,13),('Lucas 9:18–36','Lc',9,18,9,36)],['Cesareia de Filipe','Galileia']),
('ministerio','Ressurreição de Lázaro',[('João 11:1–44','Jo',11,1,11,44)],['Betânia','Jerusalém']),
('paixao','Entrada de Jesus em Jerusalém',[('Mateus 21:1–11','Mt',21,1,21,11),('Lucas 19:28–44','Lc',19,28,19,44)],['Jerusalém','Betfagé','Monte das Oliveiras']),
('paixao','Última Ceia e instituição da Ceia do Senhor',[('Mateus 26:17–30','Mt',26,17,26,30),('Lucas 22:7–23','Lc',22,7,22,23)],['Jerusalém']),
('paixao','Oração no Getsêmani e prisão de Jesus',[('Mateus 26:36–56','Mt',26,36,26,56),('João 18:1–12','Jo',18,1,18,12)],['Getsêmani','Monte das Oliveiras','Jerusalém']),
('paixao','Julgamento e crucificação',[('Mateus 27:1–66','Mt',27,1,27,66),('Marcos 15:1–47','Mc',15,1,15,47),('Lucas 23:1–56','Lc',23,1,23,56),('João 19:1–42','Jo',19,1,19,42)],['Jerusalém','Gólgota']),
('paixao','Ressurreição de Jesus',[('Mateus 28:1–20','Mt',28,1,28,20),('Lucas 24:1–53','Lc',24,1,24,53),('João 20:1–31','Jo',20,1,20,31)],['Jerusalém']),
('igreja','Aparições de Jesus ressuscitado',[('Lucas 24:13–49','Lc',24,13,24,49),('João 20:19–29','Jo',20,19,20,29),('João 21:1–25','Jo',21,1,21,25)],['Jerusalém','Emaús']),
('igreja','Ascensão de Jesus',[('Lucas 24:50–53','Lc',24,50,24,53),('Atos 1:1–11','At',1,1,1,11)],['Jerusalém','Betânia']),
('igreja','Pentecostes e nascimento da igreja',[('Atos 2:1–47','At',2,1,2,47)],['Jerusalém']),
('igreja','Primeira comunidade cristã e perseguição',[('Atos 2:42–5:42','At',2,42,5,42)],['Jerusalém']),
('igreja','Conversão de Saulo',[('Atos 9:1–31','At',9,1,9,31)],['Damasco','Jerusalém']),
('igreja','Expansão da igreja e viagens missionárias',[('Atos 13:1–20:38','At',13,1,20,38)],['Antioquia','Chipre','Éfeso','Macedônia','Jerusalém']),
('igreja','Prisão de Paulo e chegada a Roma',[('Atos 21:1–28:31','At',21,1,28,31)],['Jerusalém','Cesareia','Roma']),
]

PLACES = {
'Jerusalém':(35.2137,31.7683,'#c2410c'),'Belém':(35.2024,31.7054,'#d97706'),'Nazaré':(35.3035,32.6996,'#15803d'),'Egito':(31.2,27.0,'#7c3aed'),'Judeia':(35.0,31.4,'#be123c'),'Jordão':(35.55,32.0,'#0369a1'),'Galileia':(35.35,32.8,'#15803d'),'Cafarnaum':(35.575,32.8803,'#15803d'),'Mar da Galileia':(35.58,32.83,'#0284c7'),'Cesareia de Filipe':(35.695,33.248,'#15803d'),'Betânia':(35.263,31.771,'#c2410c'),'Betfagé':(35.248,31.778,'#ea580c'),'Monte das Oliveiras':(35.244,31.778,'#ea580c'),'Getsêmani':(35.239,31.779,'#ea580c'),'Gólgota':(35.229,31.778,'#be123c'),'Emaús':(34.99,31.84,'#0f766e'),'Damasco':(36.2765,33.5138,'#6d28d9'),'Antioquia':(36.16,36.2,'#6d28d9'),'Chipre':(33.43,35.1,'#6d28d9'),'Éfeso':(27.34,37.94,'#6d28d9'),'Macedônia':(22.9,40.6,'#6d28d9'),'Cesareia':(34.89,32.5,'#0369a1'),'Roma':(12.4964,41.9028,'#6d28d9')}

@asynccontextmanager
async def lifespan(app):
    init_db()
    yield

app = FastAPI(title='Mapa bíblico', version='1.0.0', lifespan=lifespan)
app.add_middleware(CORSMiddleware, allow_origins=os.getenv('CORS_ORIGINS','http://localhost:3000').split(','), allow_methods=['*'], allow_headers=['*'])


def init_db():
    with engine.begin() as c:
        c.execute(text('CREATE EXTENSION IF NOT EXISTS postgis'))
        c.execute(text('''CREATE TABLE IF NOT EXISTS periods (id text primary key,label text not null,date_label text not null,summary text not null,features jsonb not null)'''))
        c.execute(text('''CREATE TABLE IF NOT EXISTS places (id text primary key,name text unique not null,color text not null,geom geometry(Point,4326) not null)'''))
        c.execute(text('''CREATE TABLE IF NOT EXISTS passages (id serial primary key,period_id text references periods(id),title text not null,reference text not null,translation text not null,verses jsonb not null)'''))
        c.execute(text('''CREATE TABLE IF NOT EXISTS passage_places (passage_id integer references passages(id) on delete cascade,place_id text references places(id),primary key(passage_id,place_id))'''))
        if c.execute(text('select count(*) from periods')).scalar() == 0:
            for p in PERIODS:
                c.execute(text('insert into periods values (:id,:label,:date,:summary,cast(:features as jsonb))'),{'id':p['id'],'label':p['label'],'date':p['date'],'summary':p['summary'],'features':json.dumps(p['geojson'])})
        if c.execute(text('select count(*) from places')).scalar() == 0:
            for name,(lon,lat,color) in PLACES.items():
                c.execute(text("insert into places values (:id,:name,:color,ST_SetSRID(ST_MakePoint(:lon,:lat),4326))"),{'id':name.lower().replace(' ','-'),'name':name,'color':color,'lon':lon,'lat':lat})
        if c.execute(text('select count(*) from passages')).scalar() == 0:
            books={b['abbrev']:b for b in json.loads(DATA.read_text(encoding='utf-8'))}
            for period,title,specs,places in PASSAGES:
                references=[]; verses=[]
                for reference,abbrev,sc,sv,ec,ev in specs:
                    references.append(reference)
                    book=books[abbrev]
                    for chapter in range(sc,ec+1):
                        for verse in range(sv if chapter==sc else 1,(ev if chapter==ec else len(book['chapters'][chapter-1]))+1):
                            verses.append({'chapter':chapter,'verse':verse,'text':book['chapters'][chapter-1][verse-1],'source':reference})
                pid=c.execute(text('insert into passages(period_id,title,reference,translation,verses) values (:period,:title,:ref,:translation,cast(:verses as jsonb)) returning id'),{'period':period,'title':title,'ref':'; '.join(references),'translation':'Almeida 1911','verses':json.dumps(verses,ensure_ascii=False)}).scalar_one()
                for name in places:
                    c.execute(text('insert into passage_places values (:pid,:place) on conflict do nothing'),{'pid':pid,'place':name.lower().replace(' ','-')})

@app.get('/api/health')
def health():
    with engine.connect() as c: c.execute(text('select PostGIS_Version()'))
    return {'status':'ok','database':'postgresql+postgis'}

@app.get('/api/periods')
def get_periods():
    with engine.connect() as c:
        rows=c.execute(text('select id,label,date_label,summary,features from periods order by case id when \'nascimento\' then 1 when \'tetrarquia\' then 2 when \'ministerio\' then 3 when \'paixao\' then 4 when \'igreja\' then 5 else 6 end')).mappings().all()
        return [dict(r) for r in rows]

@app.get('/api/passages')
def get_passages(period_id: str | None = None):
    query='''select p.id,p.period_id,p.title,p.reference,p.translation,p.verses,coalesce(json_agg(json_build_object('id',pl.id,'name',pl.name,'color',pl.color,'lon',ST_X(pl.geom),'lat',ST_Y(pl.geom)) order by pl.name) filter(where pl.id is not null),'[]') places from passages p left join passage_places pp on pp.passage_id=p.id left join places pl on pl.id=pp.place_id'''
    params={}
    if period_id:
        query+=' where p.period_id=:period_id'; params['period_id']=period_id
    query+=' group by p.id order by p.id'
    with engine.connect() as c: return [dict(r) for r in c.execute(text(query),params).mappings().all()]

@app.get('/api/passages/{passage_id}')
def get_passage(passage_id: int):
    items=get_passages()
    for item in items:
        if item['id']==passage_id: return item
    raise HTTPException(404,'Passagem não encontrada')
