from mongita.options import set_option, get_option


def test_get_option():
    assert get_option(None, 'path') is None
    assert get_option({'path': 'value'}, 'path') == 'value'
    assert get_option({'path': {'path2': 'value'}}, 'path', 'path2') == 'value'

def test_set_option():
    set_option({}, 'value', 'path')
    set_option({'path': None}, 'value', 'path')
    set_option({}, 'value', 'path', 'path2')