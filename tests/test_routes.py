######################################################################
# Copyright 2016, 2023 John J. Rofrano. All Rights Reserved.
#
# Licensed under the Apache License, Version 2.0 (the "License");
######################################################################
"""
Product API Service Test Suite

Test cases can be run with:
    nosetests -v --with-spec --spec-color
"""

import os
import logging
from decimal import Decimal
from unittest import TestCase

from service import app
from service.common import status
from service.models import db, init_db, Product
from tests.factories import ProductFactory

DATABASE_URI = os.getenv(
    "DATABASE_URI",
    "postgresql://postgres:postgres@localhost:5432/postgres"
)

BASE_URL = "/products"


######################################################################
# TEST CASES
######################################################################
# pylint: disable=too-many-public-methods
class TestProductRoutes(TestCase):
    """Product Service Tests"""

    @classmethod
    def setUpClass(cls):
        app.config["TESTING"] = True
        app.config["DEBUG"] = False
        app.config["SQLALCHEMY_DATABASE_URI"] = DATABASE_URI
        app.logger.setLevel(logging.CRITICAL)
        init_db(app)

    @classmethod
    def tearDownClass(cls):
        db.session.close()

    def setUp(self):
        self.client = app.test_client()
        db.session.query(Product).delete()
        db.session.commit()

    def tearDown(self):
        db.session.remove()

    ############################################################
    # Utility function
    ############################################################

    def _create_products(self, count=1):
        products = []
        for _ in range(count):
            test_product = ProductFactory()
            response = self.client.post(
                BASE_URL,
                json=test_product.serialize()
            )

            self.assertEqual(
                response.status_code,
                status.HTTP_201_CREATED
            )

            new_product = response.get_json()
            test_product.id = new_product["id"]
            products.append(test_product)

        return products

    ############################################################
    # TESTS
    ############################################################

    def test_index(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn(
            b"Product Catalog Administration",
            response.data
        )

    def test_health(self):
        response = self.client.get("/health")
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        data = response.get_json()
        self.assertEqual(data["message"], "OK")

    ############################################################
    # CREATE
    ############################################################

    def test_create_product(self):
        test_product = ProductFactory()

        response = self.client.post(
            BASE_URL,
            json=test_product.serialize()
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_201_CREATED
        )

        location = response.headers.get("Location")
        self.assertIsNotNone(location)

        data = response.get_json()

        self.assertEqual(data["name"], test_product.name)
        self.assertEqual(
            data["description"],
            test_product.description
        )
        self.assertEqual(
            Decimal(data["price"]),
            test_product.price
        )
        self.assertEqual(
            data["available"],
            test_product.available
        )
        self.assertEqual(
            data["category"],
            test_product.category.name
        )

    def test_create_product_with_no_name(self):
        product = self._create_products(1)[0]

        data = product.serialize()
        del data["name"]

        response = self.client.post(
            BASE_URL,
            json=data
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_400_BAD_REQUEST
        )

    def test_create_product_no_content_type(self):
        response = self.client.post(
            BASE_URL,
            data="bad data"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
        )

    def test_create_product_wrong_content_type(self):
        response = self.client.post(
            BASE_URL,
            data={},
            content_type="plain/text"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_415_UNSUPPORTED_MEDIA_TYPE
        )

    ############################################################
    # CONTINUE IN PART 2
    ############################################################

        ############################################################
    # READ
    ############################################################

    def test_get_product(self):
        """It should Get a single Product"""
        test_product = self._create_products(1)[0]

        response = self.client.get(f"{BASE_URL}/{test_product.id}")
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.get_json()
        self.assertEqual(data["name"], test_product.name)
        self.assertEqual(data["description"], test_product.description)
        self.assertEqual(Decimal(data["price"]), test_product.price)
        self.assertEqual(data["available"], test_product.available)
        self.assertEqual(data["category"], test_product.category.name)

    def test_get_product_not_found(self):
        """It should not Get a Product that is not found"""
        response = self.client.get(f"{BASE_URL}/0")
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)

    ############################################################
    # UPDATE
    ############################################################

    def test_update_product(self):
        """It should Update an existing Product"""
        test_product = self._create_products(1)[0]

        test_product.description = "Updated description"

        response = self.client.put(
            f"{BASE_URL}/{test_product.id}",
            json=test_product.serialize()
        )

        self.assertEqual(response.status_code, status.HTTP_200_OK)

        updated_product = response.get_json()

        self.assertEqual(updated_product["id"], test_product.id)
        self.assertEqual(
            updated_product["description"],
            "Updated description"
        )

    ############################################################
    # DELETE
    ############################################################

    def test_delete_product(self):
        """It should Delete a Product"""

        test_product = self._create_products(1)[0]

        response = self.client.delete(
            f"{BASE_URL}/{test_product.id}"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_204_NO_CONTENT
        )

        response = self.client.get(
            f"{BASE_URL}/{test_product.id}"
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_404_NOT_FOUND
        )

    ############################################################
    # LIST ALL
    ############################################################

    def test_list_all_products(self):
        """It should List all Products"""

        self._create_products(5)

        response = self.client.get(BASE_URL)

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        data = response.get_json()

        self.assertEqual(len(data), 5)

    ############################################################
    # QUERY BY NAME
    ############################################################

    def test_query_product_by_name(self):
        """It should Query Products by Name"""

        products = self._create_products(5)

        test_name = products[0].name

        expected = len(
            [p for p in products if p.name == test_name]
        )

        response = self.client.get(
            BASE_URL,
            query_string={"name": test_name}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        data = response.get_json()

        self.assertEqual(len(data), expected)

        for product in data:
            self.assertEqual(product["name"], test_name)

    ############################################################
    # CONTINUE IN PART 3
    ############################################################

        ############################################################
    # QUERY BY CATEGORY
    ############################################################

    def test_query_product_by_category(self):
        """It should Query Products by Category"""

        products = self._create_products(10)

        test_category = products[0].category.name

        expected = len(
            [p for p in products if p.category.name == test_category]
        )

        response = self.client.get(
            BASE_URL,
            query_string={"category": test_category}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        data = response.get_json()

        self.assertEqual(len(data), expected)

        for product in data:
            self.assertEqual(product["category"], test_category)

    ############################################################
    # QUERY BY AVAILABILITY
    ############################################################

    def test_query_product_by_availability(self):
        """It should Query Products by Availability"""

        products = self._create_products(10)

        test_available = products[0].available

        expected = len(
            [p for p in products if p.available == test_available]
        )

        response = self.client.get(
            BASE_URL,
            query_string={"available": str(test_available).lower()}
        )

        self.assertEqual(
            response.status_code,
            status.HTTP_200_OK
        )

        data = response.get_json()

        self.assertEqual(len(data), expected)

        for product in data:
            self.assertEqual(product["available"], test_available)

    ############################################################
    # Utility functions
    ############################################################

    def get_product_count(self):
        """save the current number of products"""

        response = self.client.get(BASE_URL)
        self.assertEqual(response.status_code, status.HTTP_200_OK)

        data = response.get_json()

        return len(data)