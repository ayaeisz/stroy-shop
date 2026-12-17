import os
from sqlalchemy import select
from app.database import Base, engine, Session
from app.models import Category, Product, User
from app.security import hash_password
DATA = [('Сухие смеси',
  [('Цемент М500, 50 кг',
    3150,
    180,
    'мешок',
    'cement',
    'Портландцемент для приготовления бетона, кладочных и монтажных растворов. Масса упаковки — 50 кг.'),
   ('Штукатурка гипсовая, 30 кг',
    3890,
    95,
    'мешок',
    'plaster',
    'Гипсовая смесь для выравнивания стен и потолков внутри сухих помещений.'),
   ('Клей плиточный, 25 кг', 2490, 120, 'мешок', 'adhesive', 'Сухая цементная смесь для укладки керамической плитки.'),
   ('Шпатлёвка финишная, 20 кг',
    4350,
    42,
    'мешок',
    'putty',
    'Финишное выравнивание стен перед окраской или оклейкой обоями.')]),
 ('Кирпич и блоки',
  [('Кирпич керамический рядовой',
    145,
    2400,
    'шт.',
    'brick',
    'Красный керамический кирпич для кладки. Размер 250 × 120 × 65 мм.'),
   ('Газоблок D500, 600 × 300 × 200 мм',
    1190,
    350,
    'шт.',
    'block',
    'Стеновой газобетонный блок для строительства перегородок и стен.'),
   ('Кирпич облицовочный', 260, 900, 'шт.', 'facing_brick', 'Лицевой кирпич для декоративной отделки фасадов.')]),
 ('Пиломатериалы',
  [('Доска обрезная 25 × 150 × 3000 мм', 2890, 120, 'шт.', 'wood', 'Хвойная обрезная доска для общестроительных работ.'),
   ('Брус 100 × 100 × 3000 мм', 6790, 65, 'шт.', 'beam', 'Хвойный брус для каркасных и вспомогательных конструкций.'),
   ('Плита OSB-3, 12 мм', 7650, 52, 'лист', 'board', 'Ориентированно-стружечная плита 2500 × 1250 мм.')]),
 ('Утепление',
  [('Минеральная вата, 50 мм', 8950, 78, 'упак.', 'insulation', 'Теплоизоляционные плиты для ненагружаемых конструкций.'),
   ('Пенополистирол, 50 мм', 1780, 140, 'лист', 'foam', 'Плита для теплоизоляционных работ, 1200 × 600 мм.')]),
 ('Отделка',
  [('Краска интерьерная белая, 10 л', 11900, 36, 'ведро', 'paint', 'Водно-дисперсионная краска для стен и потолков.'),
   ('Грунтовка глубокого проникновения, 5 л',
    3290,
    64,
    'канистра',
    'primer',
    'Подготовка впитывающих оснований перед отделочными работами.'),
   ('Плитка керамическая 300 × 600 мм',
    5490,
    85,
    'м²',
    'tile',
    'Матовая плитка для облицовки стен, цена за квадратный метр.'),
   ('Гипсокартон 12,5 мм', 3890, 110, 'лист', 'drywall', 'Гипсокартонный лист для внутренних перегородок и облицовки.')]),
 ('Инструменты и крепёж',
  [('Шуруповёрт аккумуляторный 18 В',
    29900,
    14,
    'шт.',
    'tools',
    'Аккумуляторный инструмент для сверления и работы с крепежом.'),
   ('Саморезы по дереву, 100 шт.', 790, 170, 'упак.', 'fastener', 'Комплект крепежа для деревянных конструкций.'),
   ('Рулетка строительная, 5 м', 1690, 48, 'шт.', 'tape', 'Рулетка с фиксатором ленты для измерительных работ.')]),
 ('Сантехника',
  [('Труба полипропиленовая 25 мм, 4 м',
    1790,
    75,
    'шт.',
    'pipe',
    'Труба для монтажа инженерных коммуникаций согласно проекту.'),
   ('Муфта полипропиленовая 25 мм', 190, 210, 'шт.', 'coupling', 'Соединительный фитинг для полипропиленовых труб.')])]
def init():
    Base.metadata.create_all(engine)
    with Session() as db:
        if not db.scalar(select(User).where(User.role=='admin')):
            db.add(User(name='Администратор',email=os.getenv('ADMIN_EMAIL','admin@stroy.local'),password_hash=hash_password(os.getenv('ADMIN_PASSWORD','Admin12345!')),role='admin'))
        from app.database import ROOT
        # A persistent seed marker prevents restoring intentionally deleted products.
        from sqlalchemy import text
        db.execute(text('CREATE TABLE IF NOT EXISTS seed_state (id INTEGER PRIMARY KEY)'))
        if not db.execute(text('SELECT id FROM seed_state WHERE id=1')).first():
            for name, products in DATA:
                c=Category(name=name);db.add(c);db.flush()
                for title,price,stock,unit,image,description in products:
                    db.add(Product(name=title,price=price,stock=stock,unit=unit,image=image,description=description,category_id=c.id))
            db.execute(text('INSERT INTO seed_state(id) VALUES (1)'))
        if not db.execute(text("SELECT id FROM seed_state WHERE id=2")).first():
            for title, old, new in [('Штукатурка гипсовая, 30 кг', 'mix', 'plaster'), ('Клей плиточный, 25 кг', 'mix', 'adhesive'), ('Шпатлёвка финишная, 20 кг', 'mix', 'putty'), ('Кирпич облицовочный', 'brick', 'facing_brick'), ('Брус 100 × 100 × 3000 мм', 'wood', 'beam'), ('Пенополистирол, 50 мм', 'insulation', 'foam'), ('Грунтовка глубокого проникновения, 5 л', 'paint', 'primer'), ('Гипсокартон 12,5 мм', 'board', 'drywall'), ('Рулетка строительная, 5 м', 'tools', 'tape'), ('Муфта полипропиленовая 25 мм', 'pipe', 'coupling')]:
                for item in db.scalars(select(Product).where(Product.name==title, Product.image==old)):
                    item.image=new
            db.execute(text("INSERT INTO seed_state(id) VALUES (2)"))
        db.commit()
