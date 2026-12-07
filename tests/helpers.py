def signed_in(store, login='tester@example.com', name='Test User', kind='email'):
    password='Test-password-2026'
    store.register(name,login,password,kind)
    store.login(login,password,kind)
    return store.user
