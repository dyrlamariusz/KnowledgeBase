#!/usr/bin/env python3
"""Seeds the database with sample history articles (used by init_all.py)."""

import os
import sys
from datetime import datetime

sys.path.append(os.path.dirname(os.path.abspath(__file__)))

from app.db.database import SessionLocal
from app.db.database_models import Article, Fragment, Tag

ARTICLES = [
    {
        "title": "Battle of Grunwald (1410)",
        "tags": ["history", "Middle Ages", "battles", "Jagiello", "Teutonic Order"],
        "paragraphs": [
            "The Battle of Grunwald, fought on 15 July 1410, was one of the most important battles in the history of "
            "Poland and Central Europe. The Polish-Lithuanian army led by King Wladyslaw II Jagiello defeated the army "
            "of the Teutonic Order.",
            "About 39,000 soldiers fought on the Polish-Lithuanian side and about 27,000 on the Teutonic side. It was "
            "one of the largest battles of medieval Europe.",
            "The battle began on the morning of 15 July 1410, when the armies faced each other on the fields between "
            "the villages of Grunwald and Tannenberg. The decisive moment came when Grand Master Ulrich von Jungingen "
            "was killed.",
            "The battle broke the military power of the Teutonic Order, strengthened the position of Poland and "
            "Lithuania in the region and marked the beginning of the decline of the Teutonic state in Prussia.",
        ],
    },
    {
        "title": "Constitution of 3 May 1791",
        "tags": ["constitution", "reforms", "Stanislaw August", "Enlightenment", "18th century"],
        "paragraphs": [
            "The Constitution of 3 May 1791 was the first modern constitution in Europe and the second in the world "
            "after the American constitution of 1787. It was adopted by the Great Sejm of the Polish-Lithuanian "
            "Commonwealth.",
            "The constitution introduced a constitutional monarchy with a hereditary throne, separated legislative, "
            "executive and judicial power, abolished the liberum veto and strengthened royal authority.",
            "Its authors were King Stanislaw August Poniatowski, Hugo Kollataj, Ignacy Potocki and Stanislaw "
            "Malachowski. The constitution was an attempt to reform a Commonwealth in deep crisis.",
            "Part of Polish society welcomed it, while conservative nobles opposed it. Russia intervened militarily, "
            "which led to the Second Partition of Poland in 1793.",
        ],
    },
    {
        "title": "Warsaw Uprising (1944)",
        "tags": ["uprising", "World War II", "Warsaw", "Home Army", "1944"],
        "paragraphs": [
            "The Warsaw Uprising was the largest military operation of the Polish underground during World War II. "
            "It lasted from 1 August to 2 October 1944 and aimed to liberate Warsaw from German occupation.",
            "The uprising started as the Red Army approached Warsaw. The Polish underground wanted to liberate the "
            "capital with its own forces and secure independence before the Soviets arrived.",
            "The insurgents numbered about 40,000 soldiers of the Home Army and other underground groups, joined by "
            "civilian volunteers. They were commanded by General Tadeusz Bor-Komorowski and General Antoni Chrusciel.",
            "The consequences were tragic: about 200,000 civilians died, 85% of the city's buildings were destroyed "
            "and the remaining population was deported. The uprising remains a symbol of courage and the fight for "
            "freedom.",
        ],
    },
    {
        "title": "Baptism of Poland (966)",
        "tags": ["baptism", "Mieszko I", "966", "Christianity", "origins of Poland"],
        "paragraphs": [
            "The Baptism of Poland in 966 was a turning point in the history of the Polish state. Duke Mieszko I "
            "accepted baptism in the Latin rite, which had great political and cultural significance.",
            "The political context included the eastward expansion of the German kingdom, the threat from the "
            "Northern March and the need for alliances with Christian rulers.",
            "Mieszko I married the Bohemian princess Dobrawa, faced political pressure from Emperor Otto I and wanted "
            "to avoid forced Christianisation.",
            "Christianity became the state religion, the first churches and monasteries were built and the Church "
            "organisation in Poland began. In the long run the baptism tied Poland to Western civilisation.",
        ],
    },
    {
        "title": "Union of Lublin (1569)",
        "tags": ["union", "Lublin", "1569", "Commonwealth", "Lithuania"],
        "paragraphs": [
            "The Union of Lublin, signed on 1 July 1569 in Lublin, united the Kingdom of Poland and the Grand Duchy of "
            "Lithuania into a single state, the Polish-Lithuanian Commonwealth.",
            "The union was driven by the threat from Ivan the Terrible's Russia, the Livonian War and the need for "
            "military strength. Negotiations at the Sejm in Lublin lasted from January to July 1569.",
            "The union created a common Sejm, Senate and king, a joint foreign and defence policy and a common "
            "currency, while Lithuania kept its own laws and administration.",
            "The Commonwealth became the largest state in 16th-century Europe, with a unique political system and a "
            "flourishing noble culture.",
        ],
    },
    {
        "title": "Solidarity and the transition (1980-1989)",
        "tags": ["Solidarity", "Lech Walesa", "martial law", "1980", "democracy"],
        "paragraphs": [
            "Solidarity, founded in 1980, was the first independent trade union in a communist country. Its activity "
            "led to the fall of communism in Poland and started the democratic transition.",
            "Solidarity grew out of the strikes at the Gdansk Shipyard in August 1980, led by Lech Walesa. The August "
            "Agreements of 31 August 1980 led to the registration of the union on 10 November 1980.",
            "Martial law, imposed on 13 December 1981 by General Wojciech Jaruzelski, led to the internment of "
            "Solidarity leaders and the banning of the union, which continued underground through the 1980s.",
            "The Round Table talks in 1989 produced an agreement between the government and the opposition, partly "
            "free elections on 4 June 1989 and a Solidarity victory, which began the political transition.",
        ],
    },
]


def create_sample_articles() -> None:
    """Creates the sample articles if the database has none."""
    db = SessionLocal()
    try:
        existing = db.query(Article).count()
        if existing:
            print(f"Database already has {existing} articles, skipping.")
            return

        tags = {}
        for article in ARTICLES:
            for name in article["tags"]:
                if name not in tags:
                    tags[name] = Tag(name=name)
                    db.add(tags[name])
        db.flush()

        for i, data in enumerate(ARTICLES, 1):
            article = Article(
                title=data["title"],
                file_path=f"sample_article_{i}.txt",
                file_type="text/plain",
                status="indexed",
                version=1,
                created_at=datetime.utcnow(),
                updated_at=datetime.utcnow(),
                created_by="system",
            )
            db.add(article)
            db.flush()
            article.tags.extend(tags[name] for name in data["tags"])

            offset = 0
            for position, paragraph in enumerate(data["paragraphs"], 1):
                db.add(Fragment(
                    article_id=article.id,
                    content=paragraph,
                    position=position,
                    start_position=offset,
                    end_position=offset + len(paragraph),
                ))
                offset += len(paragraph) + 2
            print(f"Created article: {article.title}")

        db.commit()
        print(f"Created {len(ARTICLES)} sample articles.")
    except Exception as exc:
        print(f"Error while creating articles: {exc}")
        db.rollback()
    finally:
        db.close()


if __name__ == "__main__":
    create_sample_articles()
