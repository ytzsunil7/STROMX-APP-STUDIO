package com.stromx.minecraft

import android.content.Context
import android.os.Bundle
import androidx.activity.ComponentActivity
import androidx.activity.compose.setContent
import androidx.compose.foundation.layout.Arrangement
import androidx.compose.foundation.layout.Column
import androidx.compose.foundation.layout.Row
import androidx.compose.foundation.layout.Spacer
import androidx.compose.foundation.layout.fillMaxSize
import androidx.compose.foundation.layout.fillMaxWidth
import androidx.compose.foundation.layout.padding
import androidx.compose.foundation.lazy.LazyColumn
import androidx.compose.foundation.lazy.items
import androidx.compose.foundation.shape.RoundedCornerShape
import androidx.compose.material3.AlertDialog
import androidx.compose.material3.Button
import androidx.compose.material3.Card
import androidx.compose.material3.CardDefaults
import androidx.compose.material3.DropdownMenu
import androidx.compose.material3.DropdownMenuItem
import androidx.compose.material3.MaterialTheme
import androidx.compose.material3.OutlinedButton
import androidx.compose.material3.OutlinedTextField
import androidx.compose.material3.Surface
import androidx.compose.material3.Text
import androidx.compose.material3.TextButton
import androidx.compose.material3.darkColorScheme
import androidx.compose.runtime.Composable
import androidx.compose.runtime.getValue
import androidx.compose.runtime.mutableStateOf
import androidx.compose.runtime.remember
import androidx.compose.runtime.setValue
import androidx.compose.ui.Alignment
import androidx.compose.ui.Modifier
import androidx.compose.ui.graphics.Color
import androidx.compose.ui.unit.dp
import org.json.JSONArray
import org.json.JSONObject
import java.util.UUID

data class LocalProfile(
    val id: String,
    val name: String,
    val version: String,
    val loader: String,
    val performance: String
)

class ProfileStore(context: Context) {
    private val prefs = context.getSharedPreferences("stromx_profiles", Context.MODE_PRIVATE)

    fun load(): List<LocalProfile> {
        val array = JSONArray(prefs.getString("profiles", "[]") ?: "[]")
        return buildList {
            for (i in 0 until array.length()) {
                val item = array.getJSONObject(i)
                add(LocalProfile(
                    id = item.optString("id"),
                    name = item.optString("name"),
                    version = item.optString("version", "1.20.1"),
                    loader = item.optString("loader", "Vanilla"),
                    performance = item.optString("performance", "Recommended")
                ))
            }
        }
    }

    fun save(profiles: List<LocalProfile>) {
        val array = JSONArray()
        profiles.forEach { p ->
            array.put(JSONObject()
                .put("id", p.id)
                .put("name", p.name)
                .put("version", p.version)
                .put("loader", p.loader)
                .put("performance", p.performance))
        }
        prefs.edit().putString("profiles", array.toString()).apply()
    }
}

class MainActivity : ComponentActivity() {
    override fun onCreate(savedInstanceState: Bundle?) {
        super.onCreate(savedInstanceState)
        val store = ProfileStore(this)
        setContent {
            MaterialTheme(colorScheme = darkColorScheme(
                primary = Color(0xFF8AB4F8),
                secondary = Color(0xFF9AA0A6),
                background = Color(0xFF0B0D10),
                surface = Color(0xFF15191F)
            )) {
                LauncherHome(store.load(), store::save)
            }
        }
    }
}

@Composable
private fun LauncherHome(initial: List<LocalProfile>, save: (List<LocalProfile>) -> Unit) {
    var profiles by remember { mutableStateOf(initial) }
    var selectedId by remember { mutableStateOf(initial.firstOrNull()?.id) }
    var showCreate by remember { mutableStateOf(false) }
    val selected = profiles.firstOrNull { it.id == selectedId }

    Surface(Modifier.fillMaxSize(), color = Color(0xFF0B0D10)) {
        Column(
            Modifier.fillMaxSize().padding(20.dp),
            verticalArrangement = Arrangement.spacedBy(16.dp)
        ) {
            Column(verticalArrangement = Arrangement.spacedBy(4.dp)) {
                Text("STROMX", color = Color(0xFF8AB4F8), style = MaterialTheme.typography.labelLarge)
                Text("Minecraft Launcher", color = Color.White, style = MaterialTheme.typography.headlineMedium)
                Text("Java Edition • Android", color = Color(0xFF9AA0A6))
            }

            Card(
                colors = CardDefaults.cardColors(containerColor = Color(0xFF15191F)),
                shape = RoundedCornerShape(18.dp)
            ) {
                Column(
                    Modifier.fillMaxWidth().padding(16.dp),
                    verticalArrangement = Arrangement.spacedBy(10.dp)
                ) {
                    Text("ACTIVE PROFILE", color = Color(0xFF8AB4F8), style = MaterialTheme.typography.labelMedium)
                    Text(selected?.name ?: "No profile selected", color = Color.White, style = MaterialTheme.typography.titleLarge)
                    Text(
                        selected?.let { "${it.version} • ${it.loader}" } ?: "Create a local profile to begin",
                        color = Color(0xFFB8C0CC)
                    )
                    Text(
                        "Launcher UI foundation only. The Java game runtime will be integrated in a later milestone.",
                        color = Color(0xFF8B949E),
                        style = MaterialTheme.typography.bodySmall
                    )
                    Button(onClick = { showCreate = true }, modifier = Modifier.fillMaxWidth()) {
                        Text("Create profile")
                    }
                }
            }

            Row(verticalAlignment = Alignment.CenterVertically) {
                Text("Local profiles", color = Color.White, style = MaterialTheme.typography.titleMedium)
                Spacer(Modifier.weight(1f))
                Text("${profiles.size} saved", color = Color(0xFF9AA0A6))
            }

            LazyColumn(verticalArrangement = Arrangement.spacedBy(10.dp)) {
                items(profiles, key = { it.id }) { profile ->
                    Card(
                        colors = CardDefaults.cardColors(
                            containerColor = if (profile.id == selectedId) Color(0xFF202B3A) else Color(0xFF15191F)
                        ),
                        shape = RoundedCornerShape(14.dp),
                        modifier = Modifier.fillMaxWidth()
                    ) {
                        Row(
                            Modifier.fillMaxWidth().padding(14.dp),
                            verticalAlignment = Alignment.CenterVertically,
                            horizontalArrangement = Arrangement.spacedBy(8.dp)
                        ) {
                            Column(Modifier.weight(1f), verticalArrangement = Arrangement.spacedBy(4.dp)) {
                                Text(profile.name, color = Color.White, style = MaterialTheme.typography.titleMedium)
                                Text("${profile.version} • ${profile.loader}", color = Color(0xFFB8C0CC))
                                Text("Performance: ${profile.performance}", color = Color(0xFF8B949E), style = MaterialTheme.typography.bodySmall)
                            }
                            OutlinedButton(onClick = { selectedId = profile.id }) {
                                Text(if (profile.id == selectedId) "Selected" else "Select")
                            }
                            TextButton(onClick = {
                                profiles = profiles.filterNot { it.id == profile.id }
                                if (selectedId == profile.id) selectedId = profiles.firstOrNull()?.id
                                save(profiles)
                            }) { Text("Delete") }
                        }
                    }
                }
            }
        }
    }

    if (showCreate) {
        CreateProfileDialog(
            onDismiss = { showCreate = false },
            onCreate = { name, version, loader, performance ->
                val newProfile = LocalProfile(UUID.randomUUID().toString(), name, version, loader, performance)
                profiles = profiles + newProfile
                selectedId = newProfile.id
                save(profiles)
                showCreate = false
            }
        )
    }
}

@Composable
private fun CreateProfileDialog(
    onDismiss: () -> Unit,
    onCreate: (String, String, String, String) -> Unit
) {
    var name by remember { mutableStateOf("My profile") }
    var version by remember { mutableStateOf("1.20.1") }
    var loader by remember { mutableStateOf("Vanilla") }
    var performance by remember { mutableStateOf("Recommended") }

    AlertDialog(
        onDismissRequest = onDismiss,
        title = { Text("New local profile") },
        text = {
            Column(verticalArrangement = Arrangement.spacedBy(8.dp)) {
                OutlinedTextField(
                    value = name,
                    onValueChange = { name = it },
                    label = { Text("Profile name") },
                    singleLine = true
                )
                ChoiceField("Minecraft version", version,
                    listOf("1.21.4", "1.21.1", "1.20.1", "1.19.4", "1.18.2", "1.16.5")) { version = it }
                ChoiceField("Loader", loader,
                    listOf("Vanilla", "Fabric", "Forge", "NeoForge", "Quilt")) { loader = it }
                ChoiceField("Performance preset", performance,
                    listOf("Recommended", "Balanced", "Visual quality", "No optimization mods")) { performance = it }
            }
        },
        confirmButton = {
            Button(
                enabled = name.isNotBlank(),
                onClick = { onCreate(name.trim(), version, loader, performance) }
            ) { Text("Save profile") }
        },
        dismissButton = { TextButton(onClick = onDismiss) { Text("Cancel") } }
    )
}

@Composable
private fun ChoiceField(
    label: String,
    value: String,
    options: List<String>,
    onSelected: (String) -> Unit
) {
    var expanded by remember { mutableStateOf(false) }
    Column {
        Text(label, color = Color(0xFFB8C0CC), style = MaterialTheme.typography.labelMedium)
        OutlinedButton(onClick = { expanded = true }, modifier = Modifier.fillMaxWidth()) {
            Text(value)
        }
        DropdownMenu(expanded = expanded, onDismissRequest = { expanded = false }) {
            options.forEach { option ->
                DropdownMenuItem(
                    text = { Text(option) },
                    onClick = {
                        onSelected(option)
                        expanded = false
                    }
                )
            }
        }
    }
}
