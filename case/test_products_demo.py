# -*- coding: UTF-8 -*-
import os
import unittest

import yaml

from apis.products_api import ProductsAPI
from utils.test_order import priority
from utils.token_manager import YAML_CONFIG_PATH
from utils.yaml_loader import get_yaml_loader


def is_local_demo_env():
    config_path = os.path.join(YAML_CONFIG_PATH, "config.yaml")
    with open(config_path, "r", encoding="utf-8") as f:
        config = yaml.safe_load(f) or {}
    return config.get("current_env") == "local_demo"


@unittest.skipUnless(is_local_demo_env(), "Product demo tests require current_env=local_demo")
@priority(10)
class ProductsDemoCase(unittest.TestCase):
    """Product Demo 闭环流程"""

    @classmethod
    def setUpClass(cls):
        cls.api = ProductsAPI()
        cls.loader = get_yaml_loader()

    @priority(1)
    def test_a_create(self):
        """步骤1：新增产品"""
        testdata = self.loader.get_testdata("products_testdata", "normal.create_product_1")
        self.api.create(custom_data=testdata)

    @priority(2)
    def test_b_list(self):
        """步骤2：查询产品列表"""
        self.api.list()

    @priority(3)
    def test_c_detail(self):
        """步骤3：查询产品详情"""
        self.api.detail()

    @priority(4)
    def test_d_update(self):
        """步骤4：更新产品"""
        testdata = self.loader.get_testdata("products_testdata", "update_product_1")
        self.api.update(custom_data=testdata)

    @priority(5)
    def test_e_delete(self):
        """步骤5：删除产品"""
        self.api.delete()
