class HttpRequest:
    def __init__(self, builder):
        self._url = builder._url
        self._method = builder._method
        self._headers = builder._headers
        self._query_params = builder._query_params
        self._body = builder._body
        self._timeout = builder._timeout

    def __str__(self):
        return f"HttpRequest(url={self._url}, method={self._method})"

    class Builder:
        def __init__(self, url):
            self._url = url
            self._method = "POST"
            self._headers = {}
            self._query_params = {}
            self._body = None
            self._timeout = 30000

        def method(self, method):
            self._method = method
            return self
        def header(self, key, value):
            self._headers[key] = value
            return self
        def query_param(self, key, value):
            self._query_params[key] = value
            return self
        def body(self, body):
            self._body = body
            return self
        def timeout(self, timeout):
            self._timeout = timeout
            return self
        def build(self):
            return HttpRequest(self)

if __name__ == "__main__":
    request = (
        HttpRequest.Builder("https://api.example.com/data")
        .method("GET")
        .header("Authorization", "Bearer token")
        .query_param("page", "1")
        .query_param("limit", "10")
        .timeout(10000)
        .build())
    print(request)