package com.example.usermgmt;

import java.util.*;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicLong;
import org.springframework.stereotype.Component;

/** In-memory demo store. Passwords are demo-only seed values, never returned by the API. */
@Component
public class Store {
    public record User(long id, String username, String displayName, String email,
                       String role, String password) {}

    private final AtomicLong nextId = new AtomicLong(1);
    private final Map<Long, User> users = new ConcurrentHashMap<>();
    private final Map<String, Long> tokens = new ConcurrentHashMap<>();

    public Store() {
        add("admin", "Admin Demo", "admin@example.com", "ADMIN", "Admin123!");
        add("alice", "Alice Demo", "alice@example.com", "USER", "Alice123!");
        add("bob", "Bob Demo", "bob@example.com", "USER", "Bob12345!");
    }

    public synchronized User add(String username, String displayName, String email,
                                 String role, String password) {
        User u = new User(nextId.getAndIncrement(), username, displayName, email, role, password);
        users.put(u.id(), u);
        return u;
    }
    public synchronized User replace(User u) { users.put(u.id(), u); return u; }
    public synchronized boolean remove(long id) { return users.remove(id) != null; }
    public Optional<User> byId(long id) { return Optional.ofNullable(users.get(id)); }
    public Optional<User> byUsername(String name) {
        return users.values().stream().filter(u -> u.username().equalsIgnoreCase(name)).findFirst();
    }
    public boolean usernameTaken(String name, long excludeId) {
        return users.values().stream().anyMatch(u -> u.id() != excludeId
                && u.username().equalsIgnoreCase(name));
    }
    public boolean emailTaken(String email, long excludeId) {
        return users.values().stream().anyMatch(u -> u.id() != excludeId
                && u.email().equalsIgnoreCase(email));
    }
    public List<User> all() {
        return users.values().stream().sorted(Comparator.comparingLong(User::id)).toList();
    }
    public String issueToken(long userId) {
        String t = UUID.randomUUID().toString();
        tokens.put(t, userId);
        return t;
    }
    public Optional<User> byToken(String token) {
        Long id = token == null ? null : tokens.get(token);
        return id == null ? Optional.empty() : byId(id);
    }
}
