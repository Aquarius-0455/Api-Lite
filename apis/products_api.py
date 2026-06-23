# -*- coding: UTF-8 -*-
"""
Product demo API wrapper.
"""

from utils.base_api import BaseAPI
from utils.exceptions import APIException
from utils.logger import logger


PRODUCT_DATA = {}
product_id = None
product_name = None


class ProductsAPI(BaseAPI):
    """Product demo API wrapper."""

    def __init__(self):
        super().__init__(module="products")

    def create(self, custom_data: dict = None):
        global PRODUCT_DATA, product_id, product_name

        try:
            response_json = self._handle_api_call(
                api_name="create",
                custom_data=custom_data or {},
            )

            PRODUCT_DATA = response_json["data"]
            product_id = PRODUCT_DATA["productId"]
            product_name = PRODUCT_DATA["name"]
            return response_json

        except APIException as e:
            logger.error(str(e))
            raise

    def list(self, name: str = None, category: str = None):
        global product_id

        override_body = {}
        if name is not None:
            override_body["name"] = name
        elif product_name:
            override_body["name"] = product_name

        if category is not None:
            override_body["category"] = category

        try:
            response_json = self._handle_api_call(
                api_name="list",
                custom_data=override_body,
            )

            rows = response_json.get("data", {}).get("list", [])
            if rows:
                product_id = rows[0]["productId"]
            return response_json

        except APIException as e:
            logger.error(str(e))
            raise

    def detail(self, target_id: str = None):
        global PRODUCT_DATA

        target_id = target_id or product_id
        if not target_id:
            raise ValueError("product_id cannot be empty")

        try:
            response_json = self._handle_api_call(
                api_name="detail",
                path_params={"product_id": target_id},
            )

            PRODUCT_DATA = response_json["data"]
            return response_json

        except APIException as e:
            logger.error(str(e))
            raise

    def update(self, target_id: str = None, custom_data: dict = None):
        global PRODUCT_DATA

        target_id = target_id or product_id
        if not target_id:
            raise ValueError("product_id cannot be empty")

        override_body = {**PRODUCT_DATA, **(custom_data or {})}

        try:
            response_json = self._handle_api_call(
                api_name="update",
                path_params={"product_id": target_id},
                custom_data=override_body,
            )

            PRODUCT_DATA = response_json["data"]
            return response_json

        except APIException as e:
            logger.error(str(e))
            raise

    def delete(self, target_id: str = None):
        target_id = target_id or product_id
        if not target_id:
            raise ValueError("product_id cannot be empty")

        try:
            response_json = self._handle_api_call(
                api_name="delete",
                path_params={"product_id": target_id},
            )

            return response_json

        except APIException as e:
            logger.error(str(e))
            raise
