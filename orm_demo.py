
import logging
from typing import Optional, List
from sqlalchemy import Text, ForeignKey, select
from sqlalchemy.orm import DeclarativeBase, Mapped, mapped_column, relationship, Session
from sqlalchemy import create_engine

# --- Phase 1: Models & Relationships ---

class Base(DeclarativeBase):
    pass

class People(Base):
    __tablename__ = 'people'

    id: Mapped[str] = mapped_column(Text, primary_key=True)
    name: Mapped[str] = mapped_column(Text, nullable=False)
    dob: Mapped[str] = mapped_column(Text, nullable=False)

    # MANY-TO-MANY RELATIONSHIP (Self-referential)
    # my_friends: People I follow
    my_friends: Mapped[List["People"]] = relationship(
        "People",
        secondary="friendships",
        primaryjoin="People.id == Friendship.user_id",
        secondaryjoin="People.id == Friendship.friend_id",
        back_populates="calls_me_friend"
    )

    # calls_me_friend: People who follow me
    calls_me_friend: Mapped[List["People"]] = relationship(
        "People",
        secondary="friendships",
        primaryjoin="People.id == Friendship.friend_id",
        secondaryjoin="People.id == Friendship.user_id",
        back_populates="my_friends"
    )

class Friendship(Base):
    __tablename__ = 'friendships'
    user_id: Mapped[str] = mapped_column(ForeignKey("people.id"), primary_key=True)
    friend_id: Mapped[str] = mapped_column(ForeignKey("people.id"), primary_key=True)

# --- Phase 2: Implementation & Query Logic ---

def run_orm_demo():
    # 1. Turn on SQLAlchemy logging
    # Using echo=True is the cleanest way to "Observe the Actual SQL under the Hood"
    print("\n" + "="*80)
    print("STARTING ORM CLIENT APP DEMO")
    print("SQL Logging (echo=True) is active. Watch for INFO: sqlalchemy.engine strings.")
    print("="*80 + "\n")

    # 2. Setup Engine (Memory DB for demo purposes)
    engine = create_engine("sqlite:///:memory:", echo=True)
    Base.metadata.create_all(engine)

    with Session(engine) as session:
        # 3. Seed Data
        print("\n[Step] Seeding database with people and friendships...")
        p1 = People(id="1", name="Alice", dob="1990-01-01")
        p2 = People(id="2", name="Bob", dob="1992-05-15")
        p3 = People(id="3", name="Charlie", dob="1985-11-20")
        p4 = People(id="4", name="Diana", dob="1995-03-10")
        
        # Configure relationships:
        p1.my_friends.append(p2) 
        p2.my_friends.append(p3) 
        p3.my_friends.append(p1)
        p4.my_friends.append(p1)
        
        session.add_all([p1, p2, p3, p4])
        session.commit()

        # 4. Add a WHERE & Sort to Person Query
        print("\n" + "="*80)
        print("QUERY: People with names starting with A or B, Sorted DESC")
        print("="*80)
        
        # This fulfills: "Add a WHERE & Sort to Person Query"
        stmt = (
            select(People)
            .where(People.name.like("A%") | People.name.like("B%"))
            .order_by(People.name.desc())
        )
        results = session.scalars(stmt).all()
        for r in results:
            print(f" >> Result found: {r.name} (DOB: {r.dob})")

        # 5. Select and Print all people and my_friends & calls_me_friend
        print("\n" + "="*80)
        print("RELATIONSHIP REPORT: Friends & Followers")
        print("="*80)
        
        # This fulfills: "Select and Print all people and my & calls-me Friends"
        all_people = session.query(People).all()
        for p in all_people:
            friends_list = ", ".join([f.name for f in p.my_friends]) or "None"
            followers_list = ", ".join([f.name for f in p.calls_me_friend]) or "None"
            
            print(f"PERSON: {p.name}")
            print(f"  > my_friends (I follow):       {friends_list}")
            print(f"  > calls_me_friend (Follow me): {followers_list}")
            print("-" * 40)

    print("\n" + "="*80)
    print("DEMO COMPLETE")
    print("="*80)

if __name__ == "__main__":
    run_orm_demo()
