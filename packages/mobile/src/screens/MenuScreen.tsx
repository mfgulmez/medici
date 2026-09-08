import React, { useEffect, useState } from 'react';
import {
  View,
  Text,
  StyleSheet,
  ScrollView,
  TouchableOpacity,
} from 'react-native';
import { Shield, Fingerprint, Lock, Globe, User, LogOut, CheckCircle2 } from 'lucide-react-native';
import * as LocalAuthentication from 'expo-local-authentication';
import * as SecureStore from 'expo-secure-store';

export function MenuScreen() {
  const [hasBiometrics, setHasBiometrics] = useState<boolean | null>(null);
  const [hasSecureStore, setHasSecureStore] = useState<boolean | null>(null);
  const [authStatus, setAuthStatus] = useState<string>('Hazır');

  useEffect(() => {
    async function checkCapabilities() {
      try {
        const biometrics = await LocalAuthentication.hasHardwareAsync();
        setHasBiometrics(biometrics);
      } catch {
        setHasBiometrics(false);
      }

      try {
        const secureStoreAvailable = await SecureStore.isAvailableAsync();
        setHasSecureStore(secureStoreAvailable);
      } catch {
        setHasSecureStore(false);
      }
    }

    checkCapabilities();
  }, []);

  const handleTestBiometrics = async () => {
    try {
      setAuthStatus('Biyometrik doğrulanıyor...');
      const isEnrolled = await LocalAuthentication.isEnrolledAsync();
      if (!isEnrolled) {
        setAuthStatus('Donanım mevcut (kayıtlı parmak izi/yüz yok)');
        return;
      }

      const result = await LocalAuthentication.authenticateAsync({
        promptMessage: 'Medici Mobile Girişi İçin Doğrulayın',
        fallbackLabel: 'PIN Kullan',
      });

      if (result.success) {
        setAuthStatus('Biyometrik doğrulama başarılı');
      } else {
        setAuthStatus('Doğrulama iptal edildi veya başarısız');
      }
    } catch (err: unknown) {
      const message = err instanceof Error ? err.message : String(err);
      setAuthStatus(`Durum: ${message}`);
    }
  };

  return (
    <ScrollView
      testID="menu-screen"
      style={styles.screen}
      contentContainerStyle={styles.content}
    >
      <View style={styles.header}>
        <Text style={styles.title}>Menü ve Ayarlar</Text>
        <Text style={styles.subtitle}>Hesap, güvenlik ve sistem tercihleri</Text>
      </View>

      {/* User Profile Card */}
      <View style={styles.card}>
        <View style={styles.profileRow}>
          <View style={styles.avatar}>
            <User size={22} color="#2563eb" />
          </View>
          <View>
            <Text style={styles.userName}>Yatırımcı Portföyü</Text>
            <Text style={styles.userEmail}>investor@medici.local</Text>
          </View>
          <View style={styles.tierBadge}>
            <Text style={styles.tierText}>Pro Tier</Text>
          </View>
        </View>
      </View>

      {/* Security & Biometrics Card */}
      <View style={styles.card}>
        <Text style={styles.cardSectionTitle}>Donanım & Güvenlik Ağ Geçitleri</Text>

        <View style={styles.settingRow}>
          <View style={styles.settingLeft}>
            <Fingerprint size={18} color="#8896ab" />
            <Text style={styles.settingText}>Biyometrik Kimlik Doğrulama</Text>
          </View>
          <Text
            style={[
              styles.settingStatus,
              hasBiometrics ? styles.textSuccess : styles.textMuted,
            ]}
          >
            {hasBiometrics === null
              ? 'Kontrol ediliyor...'
              : hasBiometrics
              ? 'Mevcut'
              : 'Donanım Yok'}
          </Text>
        </View>

        <View style={styles.settingRow}>
          <View style={styles.settingLeft}>
            <Lock size={18} color="#8896ab" />
            <Text style={styles.settingText}>Güvenli Oturum Deposu (SecureStore)</Text>
          </View>
          <Text
            style={[
              styles.settingStatus,
              hasSecureStore ? styles.textSuccess : styles.textMuted,
            ]}
          >
            {hasSecureStore === null
              ? 'Kontrol ediliyor...'
              : hasSecureStore
              ? 'Aktif'
              : 'Yok'}
          </Text>
        </View>

        <TouchableOpacity
          accessibilityRole="button"
          accessibilityLabel="Biyometriyi Doğrula"
          onPress={handleTestBiometrics}
          activeOpacity={0.8}
          style={styles.bioButton}
        >
          <Text style={styles.bioButtonText}>Biyometriyi Test Et</Text>
        </TouchableOpacity>

        <Text style={styles.statusText}>{authStatus}</Text>
      </View>

      {/* System Preferences */}
      <View style={styles.card}>
        <Text style={styles.cardSectionTitle}>Uygulama Tercihleri</Text>

        <View style={styles.settingRow}>
          <View style={styles.settingLeft}>
            <Globe size={18} color="#8896ab" />
            <Text style={styles.settingText}>Dil / Language</Text>
          </View>
          <Text style={styles.settingStatus}>Türkçe (TR)</Text>
        </View>

        <View style={styles.settingRow}>
          <View style={styles.settingLeft}>
            <Shield size={18} color="#8896ab" />
            <Text style={styles.settingText}>Sürüm</Text>
          </View>
          <Text style={styles.settingStatus}>v0.1.0 (Expo SDK 53)</Text>
        </View>
      </View>
    </ScrollView>
  );
}

const styles = StyleSheet.create({
  screen: {
    flex: 1,
    backgroundColor: '#0a0e17',
  },
  content: {
    padding: 16,
    paddingBottom: 40,
  },
  header: {
    marginBottom: 16,
  },
  title: {
    fontSize: 22,
    fontWeight: '800',
    color: '#f8fafc',
  },
  subtitle: {
    fontSize: 13,
    color: '#8896ab',
    marginTop: 4,
  },
  card: {
    backgroundColor: '#111827',
    borderWidth: 1,
    borderColor: 'rgba(255, 255, 255, 0.08)',
    borderRadius: 16,
    padding: 16,
    marginBottom: 14,
  },
  cardSectionTitle: {
    fontSize: 13,
    fontWeight: '700',
    color: '#cbd5e1',
    textTransform: 'uppercase',
    letterSpacing: 0.5,
    marginBottom: 12,
  },
  profileRow: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 12,
  },
  avatar: {
    width: 44,
    height: 44,
    borderRadius: 22,
    backgroundColor: 'rgba(37, 99, 235, 0.15)',
    alignItems: 'center',
    justifyContent: 'center',
  },
  userName: {
    fontSize: 15,
    fontWeight: '700',
    color: '#f8fafc',
  },
  userEmail: {
    fontSize: 12,
    color: '#8896ab',
  },
  tierBadge: {
    marginLeft: 'auto',
    backgroundColor: 'rgba(147, 51, 234, 0.15)',
    borderWidth: 1,
    borderColor: 'rgba(147, 51, 234, 0.3)',
    borderRadius: 6,
    paddingHorizontal: 8,
    paddingVertical: 3,
  },
  tierText: {
    fontSize: 11,
    fontWeight: '700',
    color: '#9333ea',
  },
  settingRow: {
    flexDirection: 'row',
    justifyContent: 'space-between',
    alignItems: 'center',
    paddingVertical: 10,
    borderBottomWidth: 1,
    borderBottomColor: 'rgba(255, 255, 255, 0.05)',
  },
  settingLeft: {
    flexDirection: 'row',
    alignItems: 'center',
    gap: 10,
  },
  settingText: {
    fontSize: 13,
    color: '#f8fafc',
    fontWeight: '500',
  },
  settingStatus: {
    fontSize: 12,
    fontWeight: '600',
    color: '#cbd5e1',
  },
  bioButton: {
    backgroundColor: '#2563eb',
    height: 44, // WCAG 2.5.5
    borderRadius: 10,
    alignItems: 'center',
    justifyContent: 'center',
    marginTop: 14,
  },
  bioButtonText: {
    color: '#ffffff',
    fontSize: 14,
    fontWeight: '700',
  },
  statusText: {
    marginTop: 8,
    fontSize: 12,
    color: '#8896ab',
    textAlign: 'center',
  },
  textSuccess: {
    color: '#10b981',
  },
  textMuted: {
    color: '#8896ab',
  },
});
