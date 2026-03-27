from typing import Annotated

import typer
from app.database import create_db_and_tables, get_session, drop_all
from app.models import User
from fastapi import Depends
from sqlmodel import select
from sqlalchemy.exc import IntegrityError

cli = typer.Typer()

@cli.command()
def initialize():
    """
    Initializes the database.

    This command drops all existing tables, recreates them,
    and inserts a default user for testing.
    """
    with get_session() as db: # Get a connection to the database
        drop_all() # delete all tables
        create_db_and_tables() #recreate all tables
        bob = User(username='bob', email='bob@mail.com', password='bobpass') # Create a new user (in memory)
        db.add(bob) # Tell the database about this new data
        db.commit() # Tell the database persist the data
        db.refresh(bob) # Update the user (we use this to get the ID from the db)
        print("Database Initialized")

@cli.command()
def get_user(username: Annotated[str, typer.Argument(help="Username of the user to retrieve")]):
    """
    Retrieves a single user by username.
    """
    with get_session() as db: # Get a connection to the database
        user = db.exec(select(User).where(User.username == username)).first()
        if not user:
            print(f'{username} not found!')
            return
        print(user)

@cli.command()
def get_all_users():
    """
    Retrieves and prints all users in the database.
    """
    with get_session() as db:
        all_users = db.exec(select(User)).all()
        if not all_users:
            print("No users found")
        else:
            for user in all_users:
                print(user)


@cli.command()
def change_email(username: Annotated[str, typer.Argument(help="Username of the user whose email to update")], 
                 new_email: Annotated[str, typer.Argument(help="New email address for the user")]):
    """
    Updates a user's email address.
    """
    with get_session() as db: # Get a connection to the database
        user = db.exec(select(User).where(User.username == username)).first()
        if not user:
            print(f'{username} not found! Unable to update email.')
            return
        user.email = new_email
        db.add(user)
        db.commit()
        print(f"Updated {user.username}'s email to {user.email}")

@cli.command()
def create_user(username: Annotated[str, typer.Argument(help="Username for the new user")], 
                email: Annotated[str, typer.Argument(help="Email for the new user")], 
                password: Annotated[str, typer.Argument(help="Password for the new user")]):
    """
    Creates a new user.

    Usernames and emails must be unique.
    """
    with get_session() as db: # Get a connection to the database
        newuser = User(username=username, email=email, password=password)
        try:
            db.add(newuser)
            db.commit()
        except IntegrityError as e:
            db.rollback() #let the database undo any previous steps of a transaction
            print(e.orig) #optionally print the error raised by the database
            print("Username or email already taken!") #give the user a useful message
        else:
            print(newuser) # print the newly created user

@cli.command()
def delete_user(username: Annotated[str, typer.Argument(help="Username of the user to delete")]):
    """
    Deletes a user by username.
    """
    with get_session() as db:
        user = db.exec(select(User).where(User.username == username)).first()
        if not user:
            print(f'{username} not found! Unable to delete user.')
            return
        db.delete(user)
        db.commit()
        print(f'{username} deleted')

@cli.command()
def find_user(query: Annotated[str, typer.Argument(help="Partial username or email to search for")]):
    """
    Finds users using a partial match on username or email.
    """
    with get_session() as db:
        users = db.exec(select(User).where((User.username.like(f"%{query}%") | (User.email.like(f"%{query}%"))))).all()
        if not users:
            print(f'No user found with matching "{query}"')
            return
        for user in users:
            print(f"ID: {user.id}, Username: {user.username}, Email: {user.email}")

@cli.command()
def find_n_users(limit: Annotated[int, typer.Argument(help="Maximum number of users to return")] = 10, 
                 offset: Annotated[int, typer.Argument(help="Number of users to skip")] = 0):
    """
    Retrieves users with pagination using limit and offset.
    """
    with get_session() as db:
        users = db.exec(select(User).limit(limit).offset(offset)).all()
        if not users:
            print(f'No users found with limit {limit} and offset {offset}')
            return 
        for user in users:
            print(f"ID: {user.id}, Username: {user.username}, Email: {user.email}")


if __name__ == "__main__":
    cli()