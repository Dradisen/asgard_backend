
from sqlalchemy.orm import registry
from sqlalchemy.sql.schema import Column, ForeignKey, Table
from sqlalchemy.ext.declarative import declarative_base

mapper_registry = registry()
Base = mapper_registry.generate_base()

