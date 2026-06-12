from models import Book, Cover, Genre, Review, Role, User, db


def seed_database():
    if Role.query.first():
        return

    roles = [
        Role(name='administrator', description='Суперпользователь с полным доступом к системе'),
        Role(name='moderator', description='Может редактировать данные о книгах и модерировать рецензии'),
        Role(name='user', description='Может оставлять рецензии на книги'),
    ]
    db.session.add_all(roles)
    db.session.flush()

    admin = User(
        login='admin',
        last_name='Волков',
        first_name='Дмитрий',
        middle_name='Андреевич',
        role_id=roles[0].id,
    )
    admin.set_password('admin123')

    moderator = User(
        login='moderator',
        last_name='Соколова',
        first_name='Марина',
        middle_name='Игоревна',
        role_id=roles[1].id,
    )
    moderator.set_password('mod123')

    user = User(
        login='user',
        last_name='Нестеров',
        first_name='Артём',
        middle_name='Павлович',
        role_id=roles[2].id,
    )
    user.set_password('user123')

    db.session.add_all([admin, moderator, user])

    genres_data = [
        'Фантастика', 'Детектив', 'Роман', 'Приключения',
        'Научная литература', 'Классика', 'Ужасы', 'Фэнтези',
    ]
    genres = [Genre(name=name) for name in genres_data]
    db.session.add_all(genres)
    db.session.flush()

    books_data = [
        {
            'title': '1984',
            'short_description': '**Антиутопия** о тоталитарном обществе, где за гражданами следит Большой Брат.',
            'year': 1949,
            'publisher': 'Secker & Warburg',
            'author': 'Джордж Оруэлл',
            'volume': 328,
            'genres': ['Классика', 'Фантастика'],
        },
        {
            'title': 'Преступление и наказание',
            'short_description': 'Роман о студенте Раскольникове и его моральных терзаниях.',
            'year': 1866,
            'publisher': 'Русский вестник',
            'author': 'Фёдор Достоевский',
            'volume': 671,
            'genres': ['Классика', 'Роман'],
        },
        {
            'title': 'Мастер и Маргарита',
            'short_description': 'Мистический роман о *дьяволе*, посетившем Москву.',
            'year': 1966,
            'publisher': 'Издательство «Москва»',
            'author': 'Михаил Булгаков',
            'volume': 480,
            'genres': ['Классика', 'Фэнтези'],
        },
        {
            'title': 'Убийство в Восточном экспрессе',
            'short_description': 'Детектив с участием **Эркюля Пуаро** в поезде.',
            'year': 1934,
            'publisher': 'Collins Crime Club',
            'author': 'Агата Кристи',
            'volume': 256,
            'genres': ['Детектив'],
        },
        {
            'title': 'Дюна',
            'short_description': 'Эпическая **фантастика** о пустынной планете Арракис.',
            'year': 1965,
            'publisher': 'Chilton Books',
            'author': 'Фрэнк Герберт',
            'volume': 412,
            'genres': ['Фантастика', 'Приключения'],
        },
        {
            'title': 'Оно',
            'short_description': 'Хоррор-роман о древнем зле в городе Дерри.',
            'year': 1986,
            'publisher': 'Viking Press',
            'author': 'Стивен Кинг',
            'volume': 1138,
            'genres': ['Ужасы'],
        },
        {
            'title': 'Краткая история времени',
            'short_description': 'Популярное изложение *космологии* и физики.',
            'year': 1988,
            'publisher': 'Bantam Dell',
            'author': 'Стивен Хокинг',
            'volume': 256,
            'genres': ['Научная литература'],
        },
        {
            'title': 'Хоббит',
            'short_description': 'Приключения **Бильбо Бэггинса** в Средиземье.',
            'year': 1937,
            'publisher': 'George Allen & Unwin',
            'author': 'Дж. Р. Р. Толкин',
            'volume': 310,
            'genres': ['Фэнтези', 'Приключения'],
        },
        {
            'title': 'Анна Каренина',
            'short_description': 'Роман о любви, чести и русском обществе XIX века.',
            'year': 1877,
            'publisher': 'Русский вестник',
            'author': 'Лев Толстой',
            'volume': 864,
            'genres': ['Классика', 'Роман'],
        },
        {
            'title': 'Солярис',
            'short_description': 'Философская **фантастика** о разумной планете.',
            'year': 1961,
            'publisher': 'MON',
            'author': 'Станислав Лем',
            'volume': 204,
            'genres': ['Фантастика'],
        },
        {
            'title': 'Шерлок Холмс: Этюд в багровых тонах',
            'short_description': 'Первое появление великого детектива.',
            'year': 1887,
            'publisher': 'Ward Lock & Co',
            'author': 'Артур Конан Дойл',
            'volume': 192,
            'genres': ['Детектив', 'Классика'],
        },
        {
            'title': 'Гарри Поттер и философский камень',
            'short_description': 'Юный волшебник начинает обучение в Хогвартсе.',
            'year': 1997,
            'publisher': 'Bloomsbury',
            'author': 'Дж. К. Роулинг',
            'volume': 332,
            'genres': ['Фэнтези', 'Приключения'],
        },
    ]

    genre_map = {g.name: g for g in genres}
    for data in books_data:
        book = Book(
            title=data['title'],
            short_description=data['short_description'],
            year=data['year'],
            publisher=data['publisher'],
            author=data['author'],
            volume=data['volume'],
        )
        book.genres = [genre_map[name] for name in data['genres']]
        db.session.add(book)

    db.session.flush()

    books = Book.query.all()
    reviews_data = [
        (books[0].id, user.id, 5, 'Потрясающая книга! Актуальна как никогда.'),
        (books[0].id, moderator.id, 4, 'Классика жанра, читается на одном дыхании.'),
        (books[3].id, user.id, 5, 'Один из лучших детективов Кристи.'),
        (books[4].id, admin.id, 5, 'Глубокий мир и отличная проработка.'),
    ]
    for book_id, user_id, rating, text in reviews_data:
        db.session.add(Review(book_id=book_id, user_id=user_id, rating=rating, text=text))

    db.session.commit()
