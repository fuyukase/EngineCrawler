#!/usr/bin/env python
# -*- coding: utf-8 -*-

from lib import my_enumerator
import re
from urllib.parse import urljoin, urlparse

class Baidu_enum(my_enumerator.Enumrator_base_threaded):

    '''
    百度搜索引擎
    www.baidu.com
    '''

    def __init__(self,options,q=None):
        super(Baidu_enum, self).__init__(options,q=q)
        self.base_url = 'https://www.baidu.com/s?wd={}&pn={}'
        self.q = q

    def _get_page(self):

        '''获取要爬取的网页数量'''

        pages = []
        for pn in range(0, self.page * 10, 10):
            pages.append(pn)
        return pages

    def send_request(self):
        pages = self._get_page()
        for pn in pages:
            url = self.base_url.format(self.search_rules,pn)
            try:
                response = self.session.get(url,headers=self.headers,timeout=self.timeout)
            except Exception:
                pass
            else:
                self._extract_url(response)
        return self.urls


    def _extract_url(self,resp):

        '''从返回的html中提取url'''

        soup = my_enumerator.build_soup(resp.text)
        html_divs = soup.find_all("a", attrs={'data-click': re.compile(r'.'), 'class': None}) or soup.select('h3 a')
        for div in html_divs:
            try:
                href = div.get('href', '').strip()
                if not href:
                    continue

                # Baidu页面经常返回相对链接，先补全。
                href = urljoin('https://www.baidu.com', href)

                # 若已经是直链并且非百度站内链接，直接保存。
                host = urlparse(href).netloc.lower()
                if host and 'baidu.com' not in host and href.startswith(('http://', 'https://')):
                    self.urls.append(href)
                    print('[-]Baidu: ' + href)
                    continue

                # 对百度中转链接尝试跟随跳转；不强制 status_code==200，避免 30x 被误判丢失。
                response = self.session.get(href, headers=self.headers, timeout=self.timeout, allow_redirects=True)
                final_url = response.url
                final_host = urlparse(final_url).netloc.lower()

                if final_url.startswith(('http://', 'https://')) and final_host and 'baidu.com' not in final_host:
                    self.urls.append(final_url)
                    print('[-]Baidu: ' + final_url)
            except Exception:
                pass

if __name__ == '__main__':
    Baidu_enum()
